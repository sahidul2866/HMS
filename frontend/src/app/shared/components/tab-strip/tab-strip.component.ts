import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';

import { TabService } from '../../../core/services/tab.service';

@Component({
  selector: 'app-tab-strip',
  standalone: true,
  imports: [CommonModule],
  changeDetection: ChangeDetectionStrategy.Eager,
  templateUrl: './tab-strip.component.html',
})
export class TabStripComponent {
  readonly tabService = inject(TabService);

  activate(path: string): void {
    this.tabService.activate(path);
  }

  close(event: MouseEvent, path: string): void {
    event.stopPropagation();
    this.tabService.close(path);
  }
}
