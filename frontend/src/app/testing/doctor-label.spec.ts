import { DoctorLabelPipe } from '../shared/pipes/doctor-label.pipe';

describe('Doctor dropdown labels', () => {
  const pipe = new DoctorLabelPipe();
  const doctor = {
    full_name: 'Dr. Example',
    username: 'saveon_dr_generated',
    email: 'saveon_dr_generated@example.invalid',
    opd_prescription_header_specialty: 'Cardiology',
  };

  it('shows saved degrees on one line without the login identifier', () => {
    expect(pipe.transform({ ...doctor, opd_prescription_header_degrees: ' MBBS,\n MD (Cardiology) ' }))
      .toBe('Dr. Example — MBBS, MD (Cardiology)');
  });

  it('uses the recorded specialty when degrees are missing or blank', () => {
    expect(pipe.transform(doctor)).toBe('Dr. Example — Cardiology');
    expect(pipe.transform({ ...doctor, opd_prescription_header_degrees: '  ' })).toBe('Dr. Example — Cardiology');
  });

  it('shows only the name when neither field is available', () => {
    expect(pipe.transform({ ...doctor, opd_prescription_header_specialty: null })).toBe('Dr. Example');
  });
});
