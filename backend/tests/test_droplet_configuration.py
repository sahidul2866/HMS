import importlib.util
import stat
import sys
from pathlib import Path
import pytest
from dotenv import dotenv_values


def configuration_tool():
    path = Path(__file__).resolve().parents[2] / 'deployment/digitalocean/configure.py'
    spec = importlib.util.spec_from_file_location('droplet_configure', path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def test_private_configuration_is_repeat_safe(tmp_path, monkeypatch):
    tool = configuration_tool()
    monkeypatch.setattr(tool, '__file__', str(tmp_path / 'configure.py'))
    public = tmp_path / 'public.pem'; public.write_text('-----BEGIN PUBLIC KEY-----\npublic-only\n-----END PUBLIC KEY-----')
    license = tmp_path / 'seed.license'; license.write_text('header.claims.signature')
    monkeypatch.setattr(sys, 'argv', ['configure.py', '--domain', 'hms.example.com', '--email', 'admin@example.com', '--public-key', str(public), '--license', str(license)])
    monkeypatch.setattr(tool.getpass, 'getpass', lambda _: 'Setup-Password-2026')
    tool.main()
    env = tmp_path / '.env'; original = env.read_bytes()
    assert stat.S_IMODE(env.stat().st_mode) == 0o600
    settings = dotenv_values(env)
    assert settings['LICENSE_PUBLIC_KEY'] == public.read_text()
    assert settings['HMS_LICENSE_TOKEN'] == license.read_text()
    assert settings['DATABASE_URL'].endswith('@db:5432/saveon')
    assert len(settings['SECRET_KEY']) >= 48
    with pytest.raises(SystemExit): tool.main()
    assert env.read_bytes() == original
