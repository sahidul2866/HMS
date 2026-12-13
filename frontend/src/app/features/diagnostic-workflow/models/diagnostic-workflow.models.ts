export interface SampleCollectionItem {
  id: string;
  lab_order_id: string;
  lab_order_item_id: string;
  patient_id: string;
  patient_number: string;
  patient_name: string;
  order_number: string;
  test_name: string;
  specimen_type: string;
  sample_barcode?: string | null;
  destination?: string | null;
  status: string;
  collected_at?: string | null;
  handed_over_at?: string | null;
  received_at?: string | null;
  container_type?: string | null;
  collection_site?: string | null;
  fasting_status?: string | null;
  patient_origin?: string | null;
  ward_cabin?: string | null;
  collection_phase?: string | null;
  phase_interval_minutes?: number | null;
  scheduled_collection_at?: string | null;
  repeat_reason?: string | null;
  can_collect?: boolean;
  can_handover?: boolean;
  can_reprint?: boolean;
  source_type?: string;
}

export interface SampleCollectionLookup {
  patient_id: string;
  patient_number: string;
  patient_name: string;
  mobile?: string | null;
  items: SampleCollectionItem[];
}

export interface SampleCollectionStats {
  total_daily_collections: number;
  pending_orders: number;
  collected: number;
  handed_over: number;
  received: number;
}

export interface ReportDelivery {
  id: string;
  invoice_id: string | null;
  patient_id: string;
  report_number: string;
  report_type: 'laboratory' | 'radiology';
  status: string;
  delivered_to?: string | null;
  receiver_relation?: string | null;
  delivered_at?: string | null;
  delivered_by_user_id?: string | null;
  envelope_label_printed_at?: string | null;
  note?: string | null;
}

export interface DeliveryReport {
  order_id: string;
  patient_id: string;
  patient_number: string;
  patient_name: string;
  service_area: 'laboratory' | 'radiology';
  item_name: string;
  status: string;
  report_release_allowed: boolean;
  report_release_status: 'ready' | 'payment_due' | 'pending' | string;
  tentative_report_at?: string | null;
  result_text?: string | null;
  completed_at?: string | null;
  invoice_id?: string | null;
  invoice_number?: string | null;
  report_number?: string | null;
  report_type?: 'laboratory' | 'radiology' | null;
}

export interface DeliveryLookup {
  patient_id: string;
  patient_number: string;
  patient_name: string;
  mobile?: string | null;
  reports: DeliveryReport[];
}

export interface ReportDeliveryStats {
  delivered_today: number;
  ready_reports: number;
  payment_due_reports: number;
  pending_reports: number;
}
