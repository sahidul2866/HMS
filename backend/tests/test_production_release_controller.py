import importlib.util
from pathlib import Path
import pytest


def controller():
    p = Path(__file__).resolve().parents[2]/'deployment/digitalocean/receive-release.py'
    spec = importlib.util.spec_from_file_location('saveon_release', p)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('command', ['', 'bash', 'deploy main', 'deploy '+'a'*40+'; id', 'scp -t /root', 'deploy '+'A'*40])
def test_forced_command_rejects_shell_and_invalid_refs(monkeypatch, command):
    monkeypatch.setenv('SSH_ORIGINAL_COMMAND', command)
    with pytest.raises(SystemExit): controller().main()


def test_controller_accepts_only_fixed_deploy_command(tmp_path, monkeypatch):
    module=controller();module.BASE=tmp_path
    sha='a'*40;seen=[]
    monkeypatch.setenv('SSH_ORIGINAL_COMMAND','deploy '+sha)
    monkeypatch.setattr(module,'deploy',lambda value:seen.append(value))
    module.main()
    assert seen==[sha]


def test_old_or_unapproved_commit_is_rejected_before_reading_images(monkeypatch):
    import io
    module=controller()
    response=io.BytesIO(b'{"object":{"sha":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}}')
    monkeypatch.setattr(module.urllib.request,'urlopen',lambda *args,**kwargs:response)
    with pytest.raises(RuntimeError,match='current save_on head'):module.deploy('a'*40)
