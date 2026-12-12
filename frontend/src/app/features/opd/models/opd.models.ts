import { Patient } from '../../patients/models/patient.models';

export interface OPDSummary {
  total_visits: number;
  waiting_visits: number;
  in_consultation_visits: number;
  completed_visits: number;
}

export interface OPDVisitOrder {
  id: string;
  order_type: string;
  service_area?: string | null;
  item_name: string;
  instructions?: string | null;
  quantity: number;
  status: string;
  result_text?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface OPDVisit {
  source_appointment_id?: string | null;
  id: string;
  visit_number: string;
  visit_date: string;
  slot_start_at?: string | null;
  department_name: string;
  doctor_user_id?: string | null;
  consulting_doctor_user_id?: string | null;
  consulting_doctor_name: string;
  visit_type: string;
  chief_complaint?: string | null;
  history_of_present_illness?: string | null;
  past_history?: string | null;
  allergy?: string | null;
  vital_signs?: string | null;
  examination_note?: string | null;
  provisional_diagnosis?: string | null;
  final_diagnosis?: string | null;
  follow_up_date?: string | null;
  follow_up_note?: string | null;
  status: string;
  queue_number?: string | null;
  queue_status?: string | null;
  queue_called_at?: string | null;
  converted_ipd_admission_id?: string | null;
  consultation_fee: number;
  consultation_discount?: number;
  consultation_total?: number;
  consultation_payment_status?: string;
  consultation_paid_at?: string | null;
  note?: string | null;
  patient: Patient;
  orders: OPDVisitOrder[];
  created_at: string;
}

export interface CreateOPDVisitPayload {
  patient_id: string;
  visit_date: string;
  slot_start_at?: string | null;
  department_name: string;
  doctor_user_id?: string | null;
  consulting_doctor_name: string;
  consultation_fee: number;
  visit_type: string;
  chief_complaint?: string | null;
  note?: string | null;
}

export interface UpdateOPDConsultationPayload {
  chief_complaint?: string | null;
  history_of_present_illness?: string | null;
  past_history?: string | null;
  allergy?: string | null;
  vital_signs?: string | null;
  examination_note?: string | null;
  provisional_diagnosis?: string | null;
  final_diagnosis?: string | null;
  follow_up_date?: string | null;
  follow_up_note?: string | null;
  note?: string | null;
}

export interface CreateOPDVisitOrderPayload {
  order_type: string;
  service_area?: string | null;
  item_name: string;
  instructions?: string | null;
  quantity: number;
}

export interface UpdateOPDVisitOrderPayload {
  service_area?: string | null;
  item_name?: string | null;
  room_number?: string | null;
  instructions?: string | null;
  quantity?: number | null;
  status?: string | null;
  result_text?: string | null;
  sample_note?: string | null;
}

export interface UpdateOPDVisitPayload {
  visit_date: string;
  department_name: string;
  doctor_user_id?: string | null;
  consulting_doctor_name: string;
  chief_complaint?: string | null;
  consultation_fee: number;
  note?: string | null;
}

export interface UpdateOPDPaymentPayload {
  amount: number;
  discount: number;
}

export interface ConvertOPDToIPDPayload {
  bed_id?: string | null;
  admitted_at: string;
  admission_type: string;
  department_name?: string | null;
  patient_condition?: string | null;
  ward_name: string;
  bed_number: string;
  doctor_user_id?: string | null;
  attending_doctor_name: string;
  diagnosis?: string | null;
  daily_charge: number;
  advance_amount: number;
  expected_discharge_date?: string | null;
}

export interface OPDVisitPageQuery {
  doctor_user_id?: string | null;
  search?: string;
  status?: string;
  payment_status?: string;
  visit_date?: string;
  sort?: 'visit_number' | 'patient' | 'department' | 'doctor' | 'fee' | 'payment' | 'status';
  direction?: 'asc' | 'desc';
  page?: number;
  /** 0 returns every matching visit */
  page_size?: number;
}

export interface OPDVisitPage {
  items: OPDVisit[];
  total: number;
  page: number;
  page_size: number;
}

export interface OPDPrescriptionRevision {
  version: number;
  status: 'finalized' | 'amended' | string;
  reason?: string | null;
  doctor_name?: string | null;
  signed_at?: string | null;
}

export interface OPDPrescriptionHistory {
  finalized: boolean;
  amendment_open: boolean;
  amendment_reason?: string | null;
  can_amend: boolean;
  current_version: number;
  revisions: OPDPrescriptionRevision[];
}
