import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';

import { ConfigurationWorkspaceComponent } from '../../../configuration/pages/configuration-workspace/configuration-workspace.component';
import { OPDSettingsComponent } from '../opd-settings/opd-settings.component';

type OPDConfigurationSection = 'doctor' | 'rules';

@Component({
  selector: 'app-opd-configuration',
  standalone: true,
  imports: [CommonModule, OPDSettingsComponent, ConfigurationWorkspaceComponent],
  templateUrl: './opd-configuration.component.html',
  styleUrls: ['./opd-configuration.component.scss'],
})
export class OPDConfigurationComponent {
  activeSection: OPDConfigurationSection = 'doctor';
}
