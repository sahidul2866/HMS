import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { SplitPaymentComponent } from '../features/billing/components/split-payment.component';
import { BillingServiceApi } from '../features/billing/services/billing.service';

describe('Cash payment defaults', () => {
  let payment: SplitPaymentComponent;
  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [SplitPaymentComponent],
      providers: [{provide: BillingServiceApi, useValue: {
        paymentOptions: () => of({bank_accounts: [], mobile_providers: []}),
      }}],
    });
    payment = TestBed.createComponent(SplitPaymentComponent).componentInstance;
    payment.total = 3998.5;
  });

  it('suggests the unreserved balance and updates it for split payments', () => {
    payment.previouslyPaid = 500;
    payment.existingPending = 300;
    expect(payment.payments).toEqual([]);
    payment.toggle('cash');
    expect(payment.entries['cash'].cash_received).toBe(3198.5);
    payment.toggle('card');
    payment.amountChanged('card', 100);
    expect(payment.entries['cash'].amount).toBe(3098.5);
    expect(payment.entries['cash'].cash_received).toBe(3098.5);
    payment.total -= 50;
    payment.ngOnChanges();
    expect(payment.entries['cash'].cash_received).toBe(3048.5);
    payment.toggle('card');
    expect(payment.entries['cash'].cash_received).toBe(3148.5);
  });

  it('keeps partial amounts and manual tender until cleared or reset', () => {
    payment.toggle('cash');
    payment.amountChanged('cash', 1000);
    expect(payment.entries['cash'].cash_received).toBe(1000);
    payment.receivedChanged(1200);
    payment.total = 1520;
    payment.ngOnChanges();
    expect(payment.entries['cash'].amount).toBe(1000);
    expect(payment.change).toBe(200);
    payment.remaining('cash');
    expect(payment.validation()).toContain('less than');
    payment.receivedChanged(null);
    payment.amountChanged('cash', 520);
    expect(payment.entries['cash'].cash_received).toBe(520);
    payment.reset();
    payment.toggle('cash');
    expect(payment.entries['cash'].cash_received).toBe(1520);
  });
});
