# Save On Health Care photo review

The photo numbers below follow the attachment order. The files are dated 21 December 2026. The forms are blank and contain no patient orders.

## Diagnostic rates

[Investigation list](saveon-investigations.csv) records the test, code, department, primary photo and row of the cash-counter chart in photo 1. The two halves of the chart use independent row numbers. A blank fee means the test was imported inactive. Open **Diagnostics → Settings → Inactive**, search by code and enter a confirmed fee before activating a test. Editing the file alone does not change saved records.

| Department | Priced | Unclear rate or grouping | No exact rate on chart | Total |
| --- | ---: | ---: | ---: | ---: |
| Laboratory | 17 | 130 | 60 | 207 |
| Imaging and procedures | 27 | 54 | 48 | 129 |
| Total | 44 | 184 | 108 | 336 |

- Laboratory rates come from chart rows 5, 7, 9, 10 and 24. Imaging rates come from rows 5, 9, 10, 14, 17, 18, 19 and 25. The chart groups several separately named tests under the same fee. Only the specified tests were assigned that fee. The repeated ETT/EEG entry in imaging row 29 was counted once.
- Confirm overwritten and handwritten prices against the current cashier list. Check individual views, contrast charges and combined panels separately. No contrast surcharge was inferred from the form.
- The pre-existing custom billing catalog in local HQ includes Complete Blood Count (18), Chest X-Ray (22) and Ultrasound Whole Abdomen (30). These values were left unchanged. Check these older entries before using them or activating replacement services.
- No medical reference ranges, report interpretations or sample handling instructions were inferred.

## Visiting doctors

[Directory](saveon-directory.json) contains 17 distinct entries. English spellings are transliterations where the notices give only Bangla. The name and specialty board in photo 3 has four entries that need clearer close-ups before publication. Positions count from the left.

| Row | Column | Readable portion |
| --- | --- | --- |
| Top | 3 | Dr. Md. … Islam (Shakil), medicine, asthma and respiratory disease |
| Top | 4 | Dr. Mushtaq Ahmed …, radiology and imaging |
| Middle | 6 | Dr. Md. … Alam Jony, orthopaedics and trauma |
| Bottom | 6 | Dr. A. S. M. … Islam, physical medicine and rehabilitation |

- Photos 4 and 9 repeat the same notice for Dr. Delwar Hossain. Photo 8 also lists him. The Diabetes & Kidney Care Foundation is described as proposed.
- Photo 11 lists fees for Dr. Fatema Haque above the separate notice for Prof. Dr. Abbas Uddin Khan. The last charge of ৳1,000 has an unclear label and was omitted. Photo 13 gives Dr. Ismail Ibne Rashid’s fees and visiting hours.
- Only room numbers displayed on the same door were assigned. Times without weekdays carry no assumed days. The directory provisions active visiting-doctor accounts for OPD and referral selection. Each account has an unshared random password; an administrator must set credentials before doctor login. Provisioning reuses matching branch staff and preserves later account edits. Only the confirmed first-visit fees for Dr. Ismail Ibne Rashid (৳600) and Dr. Fatema Haque (৳700) are imported. Configure follow-up rules, other fees and bookable schedules before registration; no visiting days or referral commission rates are inferred. Existing directory-only installations are repaired by the production entrypoint on redeployment.
- The Friday assistance notice in photo 2 was not converted into a billing rule. The adjacent hearing centre sign in photo 15 was not treated as a confirmed hospital department.

## Photo key

| Number | Time (PM) | Content |
| --- | --- | --- |
| 1 | 6.42.03 | Cash-counter rate chart |
| 2 | 6.42.04 (1) | Services and helplines |
| 3 | 6.42.04 | Specialist board |
| 4 | 6.42.05 | Nephrology notice |
| 5 | 6.42.06 (1) | Imaging requisition, address and opening hours |
| 6 | 6.42.06 | Laboratory requisition |
| 7 | 6.46.44 | Room 302 |
| 8 | 6.49.11 | Nephrology door |
| 9 | 6.50.13 | Repeat of photo 4 |
| 10 | 6.52.21 | Room 306 |
| 11 | 6.52.22 | Fee notice and paediatric physician |
| 12 | 6.52.23 (1) | Dermatology and physical medicine |
| 13 | 6.52.23 | Paediatric visiting hours and fees |
| 14 | 6.52.24 | Room 408 |
| 15 | 6.52.25 | Medicine and psychiatry, neighbouring audiology sign |

## Photo supplement, 24 December 2026

The ten reattached photos match the existing source set: 17 identified physicians and 336 distinct laboratory/imaging catalog entries. The repeat nephrology poster is one physician, not an additional account. Four partially legible roster entries remain in `unresolved_doctors` for review and do not create guessed staff identities.

The seed now stores all 336 catalog source rows, their original photo/row references, the ten-photo inventory and pending identity/price issues in the branch-scoped **Save On source photo review and catalog provenance** configuration profile. Existing installations receive this supplement once on production startup. It adds the CCTV/backup electricity, AIDS/drug/cancer-marker/cardiac-enzyme and FibroScan/proctoscopy service descriptions and the Friday assistance notice. The assistance notice is informational and does not impose a discount or create a patient record.

Imported physician accounts receive missing prescription display fields, room references and the existing OPD Consultation department. Operator-entered values, passwords, inactive accounts and configured fees remain intact. Unknown weekdays do not create bookable schedules. The proposed foundation remains an informational note. The blank requisitions do not create patient orders. The existing 44 confirmed prices remain billable; 292 unconfirmed or absent prices remain inactive for review.
