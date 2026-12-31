import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { BillingServiceApi } from '../services/billing.service';

export interface PaymentEntry {
 payment_method: string; amount: number; status: 'pending'|'settled'; payment_provider?: string;
 reference_number?: string; cash_received?: number|null; bank_account_id?: string; bank_name?: string;
 cheque_date?: string; transfer_date?: string;
}
@Component({selector:'app-split-payment',standalone:true,imports:[CommonModule,FormsModule],templateUrl:'./split-payment.component.html',changeDetection: ChangeDetectionStrategy.Eager,
styleUrls:['./split-payment.component.scss']})
export class SplitPaymentComponent {
 @Input() total = 0; @Input() previouslyPaid = 0; @Input() existingPending = 0; @Input() disabled = false;
 @Output() changed = new EventEmitter<void>();
 readonly methods=[{key:'cash',label:'Cash',icon:'▣'},{key:'card',label:'Card',icon:'▰'},{key:'mobile_banking',label:'Mobile Banking',icon:'▯'},{key:'bangla_qr',label:'Bangla QR',icon:'▦'},{key:'bank_transfer',label:'Bank Transfer',icon:'▥'},{key:'cheque',label:'Cheque',icon:'▤'}];
 entries:Record<string,PaymentEntry>={}; selected:string[]=[];
 private useRemainingCash = true;
 private receivedEdited = false;
 banks:Array<{id:string;name:string}>=[];providers=['bkash','nagad','rocket','upay','other']; optionsError='';
 private readonly api=inject(BillingServiceApi);
 constructor(){this.api.paymentOptions().subscribe({next:o=>{this.banks=o.bank_accounts;this.providers=o.mobile_providers;},error:()=>this.optionsError='Payment settings could not load. Retry before choosing bank transfer.'});}
 toggle(key:string):void {
  if(this.disabled)return;
  if(this.selected.includes(key)) {
   this.selected=this.selected.filter(k=>k!==key);
   if(key==='cash') {
    delete this.entries[key];
    this.useRemainingCash=true;
    this.receivedEdited=false;
   }
  } else {
   this.entries[key] ||= {payment_method:key,amount:0,status:key==='cash'?'settled':'pending',payment_provider:key==='mobile_banking'?'bkash':undefined};
   this.selected=[...this.selected,key];
   setTimeout(()=>{
    const field=document.getElementById('payment-amount-'+key) as HTMLInputElement | null;
    field?.focus();
    field?.select();
   });
  }
  this.syncCash();
  this.changed.emit();
 }
 ngOnChanges():void { this.syncCash(); }
 private available(key:string):number {
  const others=this.payments.filter(p=>p.payment_method!==key).reduce((s,p)=>s+Number(p.amount||0),0);
  return Math.max(0,Math.round((this.total-this.previouslyPaid-this.existingPending-others)*100)/100);
 }
 private syncCash():void {
  if(!this.selected.includes('cash'))return;
  const cash=this.entries['cash'];
  if(this.useRemainingCash)cash.amount=this.available('cash');
  if(!this.receivedEdited)cash.cash_received=cash.amount;
 }
 amountChanged(key:string,amount:number):void {
  this.entries[key].amount=amount;
  if(key==='cash')this.useRemainingCash=false;
  this.syncCash();
  this.changed.emit();
 }
 receivedChanged(value:number|null):void {
  this.entries['cash'].cash_received=value;
  this.receivedEdited=value!=null;
  this.changed.emit();
 }
 get payments():PaymentEntry[]{return this.selected.map(k=>({...this.entries[k]}));}
 get settled():number{return this.payments.filter(p=>p.status==='settled').reduce((s,p)=>s+Number(p.amount||0),0);}
 get pending():number{return this.payments.filter(p=>p.status==='pending').reduce((s,p)=>s+Number(p.amount||0),0);}
 get outstanding():number{return Math.max(0,this.total-this.previouslyPaid-this.settled);}
 get change():number{const cash=this.selected.includes('cash')?this.entries['cash']:null;return cash?Math.max(0,Number(cash.cash_received||0)-Number(cash.amount||0)):0;}
 remaining(key:string):void {
  if(key==='cash')this.useRemainingCash=true;
  this.entries[key].amount=this.available(key);
  this.syncCash();
  this.changed.emit();
 }
 confirm(key:string,checked:boolean):void{this.entries[key].status=checked?'settled':'pending';this.changed.emit();}
 validation():string|null {
  for(const p of this.payments){
   if(!Number.isFinite(Number(p.amount))||p.amount<=0||Math.abs(p.amount*100-Math.round(p.amount*100))>0.00001)return 'Enter a positive payment amount with at most two decimal places.';
   if(p.payment_method!=='cash'&&!p.reference_number?.trim())return 'Enter the actual transaction reference for each non-cash payment.';
   if(p.payment_method==='cash'&&p.cash_received!=null&&p.cash_received<p.amount)return 'Cash received cannot be less than the cash payment.';
   if(p.payment_method==='cheque'&&(!p.bank_name||!p.cheque_date))return 'Enter the cheque bank and cheque date.';
   if(p.payment_method==='bank_transfer'&&!p.bank_account_id)return 'Select a configured bank account.';
  }
  if(this.settled+this.pending>Math.round((this.total-this.previouslyPaid-this.existingPending)*100)/100)return 'Payment exceeds the available outstanding balance. Resolve existing pending payments first.';
  return null;
 }
 reset():void{this.entries={};this.selected=[];this.useRemainingCash=true;this.receivedEdited=false;this.changed.emit();}
 protectEnter(event:KeyboardEvent):void{if(event.key==='Enter'&&(event.target as HTMLElement).tagName!=='BUTTON'){event.preventDefault();event.stopPropagation();}}
 money(value:number):string{return new Intl.NumberFormat('en-BD',{style:'currency',currency:'BDT'}).format(value);}
}
