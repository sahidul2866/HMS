"""Bangladeshi reference data: names, places, clinical content, medicines, tests, prices (BDT)."""

MALE_FIRST = [
    "Md. Rafiqul", "Md. Kamrul", "Md. Shahidul", "Md. Mizanur", "Md. Habibur", "Md. Anisur", "Md. Jahangir", "Md. Nazmul",
    "Md. Saiful", "Md. Rezaul", "Md. Mahbubur", "Md. Abdul", "Md. Aminul", "Md. Mostafizur", "Md. Shafiqul", "Md. Zahid",
    "Tanvir", "Rakib", "Sabbir", "Arif", "Imran", "Fahim", "Nayeem", "Shakil", "Rasel", "Sohel", "Mahmud", "Ashraf",
    "Tareq", "Rubel", "Sajib", "Mehedi", "Nahid", "Tamim", "Ridwan", "Ayaan", "Zarif", "Farhan", "Siam", "Rafsan",
    "Shahriar", "Asif", "Hasib", "Jubayer", "Mahin", "Ishtiaque", "Kawsar", "Mamun", "Jewel", "Liton", "Shamim",
    "Abul Kalam", "Abdur Rahim", "Golam Mostafa", "Nurul Islam", "Abdul Karim", "Abu Bakar", "Mofizul", "Delwar",
    "Anwar", "Sirajul", "Babul", "Alamgir", "Monir", "Jasim", "Hanif", "Khorshed",
    "Sujon", "Pranto", "Dipu", "Bappy", "Ripon",
]
FEMALE_FIRST = [
    "Fatema", "Ayesha", "Nusrat", "Sumaiya", "Tasnia", "Nabila", "Sadia", "Farzana", "Shirin", "Rokeya", "Rahima",
    "Jannatul", "Mst. Rehana", "Mst. Shahana", "Mst. Kulsum", "Mst. Rashida", "Mst. Momena", "Mst. Hasina", "Nasrin",
    "Shamima", "Taslima", "Lutfun", "Afroza", "Dilruba", "Sharmin", "Sabina", "Moushumi", "Tahmina", "Umme Habiba",
    "Mahfuza", "Sanjida", "Tanjila", "Mim", "Riya", "Anika", "Labiba", "Zarin", "Raisa", "Ishrat", "Nafisa", "Tasnim",
    "Ritu", "Bithi", "Popy", "Lipi", "Jesmin", "Rozina", "Parvin", "Kohinoor",
    "Ferdousi", "Monowara", "Hosne Ara", "Rokshana", "Selina", "Khaleda", "Anjuman", "Morium", "Josna", "Halima",
]
SURNAMES = [
    "Hossain", "Rahman", "Islam", "Ahmed", "Uddin", "Akter", "Begum", "Khatun", "Chowdhury", "Sarker", "Miah",
    "Talukder", "Bhuiyan", "Mollah", "Sheikh", "Khan", "Kabir", "Haque", "Alam", "Karim", "Siddique", "Mridha",
    "Howlader", "Majumder", "Hasan", "Ali", "Jahan", "Sultana", "Parvin", "Nahar", "Ferdous", "Mahmud", "Bhuiya",
    "Munshi", "Prodhan", "Fakir", "Mondol", "Shikder", "Bepari",
]
# minority communities (~12% of Bangladesh): names must stay consistent with surnames
HINDU_MALE = ["Sourav", "Arnab", "Partho", "Tapos", "Shuvo", "Prosenjit", "Biplob", "Sanjoy", "Dipankar", "Gautam", "Ashok", "Subrata", "Ratan", "Pradip", "Utpal", "Nitai", "Shyamal", "Anup"]
HINDU_FEMALE = ["Arpita", "Puja", "Moumita", "Shampa", "Rina", "Sumitra", "Mitali", "Shikha", "Dipali", "Anjali", "Rupa", "Krishna", "Bonani", "Shuktara", "Tanushree"]
HINDU_SURNAMES = ["Das", "Saha", "Roy", "Chakraborty", "Ghosh", "Dey", "Paul", "Biswas", "Sen", "Sarker", "Majumder", "Datta", "Bhattacharjee", "Mondal", "Kundu", "Sutradhar", "Debnath", "Shil"]
CHRISTIAN_MALE = ["John", "Peter", "Robin", "Stephen", "Paul", "Dominic", "Anthony"]
CHRISTIAN_FEMALE = ["Mary", "Shirley", "Elizabeth", "Rita", "Monica", "Agnes", "Jessica"]
CHRISTIAN_SURNAMES = ["Gomes", "Rozario", "D'Costa", "Corraya", "Gonsalves", "Baroi"]
BUDDHIST_MALE = ["Sanjib", "Jyotirmoy", "Bodhipal", "Shuvro", "Ujjal"]
BUDDHIST_FEMALE = ["Sushmita", "Rinku", "Jharna", "Mitra", "Tanima"]
BUDDHIST_SURNAMES = ["Barua", "Chakma", "Marma", "Mutsuddi"]
FEMALE_ONLY_SURNAMES = {"Akter", "Begum", "Khatun", "Jahan", "Sultana", "Parvin", "Nahar"}

AREAS = [
    ("Mirpur-10", "Dhaka-1216"), ("Mirpur-2", "Dhaka-1216"), ("Pallabi", "Dhaka-1216"), ("Dhanmondi", "Dhaka-1209"),
    ("Mohammadpur", "Dhaka-1207"), ("Shyamoli", "Dhaka-1207"), ("Uttara Sector 7", "Dhaka-1230"),
    ("Uttara Sector 11", "Dhaka-1230"), ("Banani", "Dhaka-1213"), ("Gulshan-1", "Dhaka-1212"), ("Badda", "Dhaka-1212"),
    ("Rampura", "Dhaka-1219"), ("Khilgaon", "Dhaka-1219"), ("Malibagh", "Dhaka-1217"), ("Motijheel", "Dhaka-1000"),
    ("Jatrabari", "Dhaka-1204"), ("Lalbagh", "Dhaka-1211"), ("Old Dhaka, Chawkbazar", "Dhaka-1211"),
    ("Tejgaon", "Dhaka-1208"), ("Farmgate", "Dhaka-1215"), ("Bashundhara R/A", "Dhaka-1229"), ("Basabo", "Dhaka-1214"),
    ("Kamrangirchar", "Dhaka-1211"), ("Demra", "Dhaka-1360"), ("Savar", "Dhaka-1340"), ("Keraniganj", "Dhaka-1310"),
    ("Tongi, Gazipur", "Gazipur-1710"), ("Gazipur Chowrasta", "Gazipur-1700"), ("Narayanganj Sadar", "Narayanganj-1400"),
    ("Siddhirganj", "Narayanganj-1430"), ("Manikganj Sadar", "Manikganj-1800"), ("Munshiganj Sadar", "Munshiganj-1500"),
]
ROADS = ["Road", "Lane", "Avenue", "Sarani"]

PHONE_PREFIXES = ["013", "014", "015", "016", "017", "018", "019"]

# (code, name, description) — clinical OPD departments added on top of the base structure.
CLINICAL_DEPARTMENTS = [
    ("MED", "Medicine", "Internal medicine OPD and indoor services"),
    ("CARD", "Cardiology", "Heart, hypertension and ECG/Echo services"),
    ("GYN", "Gynaecology & Obstetrics", "Antenatal care, gynae OPD and labour room"),
    ("PED", "Paediatrics", "Child health and neonatal care"),
    ("ORTH", "Orthopaedics", "Bone, joint and trauma care"),
    ("SURG", "General Surgery", "General and laparoscopic surgery"),
    ("ENT", "ENT", "Ear, nose and throat"),
    ("DERM", "Dermatology", "Skin, VD and cosmetology"),
    ("NEUR", "Neurology", "Brain, nerve and stroke care"),
    ("EYE", "Ophthalmology", "Eye OPD and cataract surgery"),
    ("DENT", "Dental", "Dental and maxillofacial care"),
    ("URO", "Urology", "Kidney stone, prostate and urinary tract"),
    ("NEPH", "Nephrology", "Kidney disease and dialysis"),
    ("GAST", "Gastroenterology", "Liver, stomach and endoscopy"),
    ("ENDO", "Endocrinology", "Diabetes, thyroid and hormone"),
    ("CHST", "Chest & Respiratory", "Asthma, COPD and TB care"),
    ("PSY", "Psychiatry", "Mental health"),
    ("EMR", "Emergency", "24/7 emergency and casualty"),
]

# department code -> (degree strings, specialty title, consultation fee range)
DOCTOR_PROFILES = {
    "MED": (["MBBS, FCPS (Medicine)", "MBBS, MD (Internal Medicine)", "MBBS, MRCP (UK)", "MBBS, FCPS (Medicine), FACP"], "Medicine Specialist", (600, 1200)),
    "CARD": (["MBBS, MD (Cardiology)", "MBBS, FCPS (Medicine), MD (Cardiology)", "MBBS, D-Card, FACC"], "Cardiologist", (1000, 1500)),
    "GYN": (["MBBS, FCPS (Obs & Gynae)", "MBBS, DGO, MCPS", "MBBS, MS (Obs & Gynae)"], "Gynaecologist & Obstetrician", (800, 1200)),
    "PED": (["MBBS, FCPS (Paediatrics)", "MBBS, DCH, MD (Paediatrics)", "MBBS, MCPS (Paediatrics)"], "Child Specialist", (700, 1000)),
    "ORTH": (["MBBS, MS (Orthopaedics)", "MBBS, D-Ortho, FCPS (Surgery)", "MBBS, MS (Ortho), AO Fellow"], "Orthopaedic Surgeon", (800, 1200)),
    "SURG": (["MBBS, FCPS (Surgery)", "MBBS, MS (Surgery), FRCS", "MBBS, FCPS (Surgery), FICS"], "General & Laparoscopic Surgeon", (800, 1200)),
    "ENT": (["MBBS, DLO, MS (ENT)", "MBBS, FCPS (ENT)"], "ENT Specialist & Head-Neck Surgeon", (700, 1000)),
    "DERM": (["MBBS, DDV, MD (Dermatology)", "MBBS, FCPS (Dermatology)"], "Skin & VD Specialist", (700, 1000)),
    "NEUR": (["MBBS, MD (Neurology)", "MBBS, FCPS (Medicine), MD (Neurology)"], "Neurologist", (1000, 1500)),
    "EYE": (["MBBS, DO, FCPS (Ophthalmology)", "MBBS, MS (Ophthalmology)"], "Eye Specialist & Surgeon", (600, 1000)),
    "DENT": (["BDS, PGT (Dental)", "BDS, MS (Conservative Dentistry)", "BDS, FCPS (OMS)"], "Dental Surgeon", (500, 800)),
    "URO": (["MBBS, MS (Urology)", "MBBS, FCPS (Surgery), MS (Urology)"], "Urologist", (1000, 1200)),
    "NEPH": (["MBBS, MD (Nephrology)", "MBBS, FCPS (Medicine), MD (Nephrology)"], "Kidney Specialist", (1000, 1500)),
    "GAST": (["MBBS, MD (Gastroenterology)", "MBBS, FCPS (Medicine), MD (Hepatology)"], "Gastroenterologist & Hepatologist", (1000, 1500)),
    "ENDO": (["MBBS, MD (Endocrinology)", "MBBS, FCPS (Medicine), CCD"], "Diabetes & Hormone Specialist", (1000, 1500)),
    "CHST": (["MBBS, MD (Chest Disease)", "MBBS, FCPS (Medicine), DTCD"], "Chest Disease Specialist", (800, 1200)),
    "PSY": (["MBBS, MD (Psychiatry)", "MBBS, FCPS (Psychiatry)"], "Psychiatrist", (1000, 1500)),
    "EMR": (["MBBS, CCD", "MBBS, FCPS (Part-II)", "MBBS"], "Emergency Medical Officer", (300, 500)),
}
# Doctors per department (sums to ~52)
DOCTORS_PER_DEPT = {"MED": 6, "CARD": 4, "GYN": 5, "PED": 4, "ORTH": 3, "SURG": 4, "ENT": 2, "DERM": 3, "NEUR": 2,
                    "EYE": 2, "DENT": 2, "URO": 2, "NEPH": 2, "GAST": 2, "ENDO": 3, "CHST": 2, "PSY": 1, "EMR": 4}
# Relative OPD load per department
DEPT_LOAD = {"MED": 22, "CARD": 9, "GYN": 12, "PED": 10, "ORTH": 7, "SURG": 6, "ENT": 5, "DERM": 6, "NEUR": 4,
             "EYE": 4, "DENT": 3, "URO": 3, "NEPH": 2, "GAST": 4, "ENDO": 8, "CHST": 4, "PSY": 1, "EMR": 0}

DOCTOR_ROOMS = [f"{floor}{n:02d}" for floor in (2, 3, 4) for n in range(1, 21)]

# ---------------------------------------------------------------------------------------------
# Medicines: (brand, generic, company, strength, form, type, purchase price, sale price) — BDT per unit
MEDICINES = [
    ("Napa", "Paracetamol", "Beximco Pharmaceuticals", "500 mg", "Tablet", "Tablet", 0.9, 1.2),
    ("Napa Extra", "Paracetamol + Caffeine", "Beximco Pharmaceuticals", "500 mg+65 mg", "Tablet", "Tablet", 2.0, 2.5),
    ("Napa Syrup", "Paracetamol", "Beximco Pharmaceuticals", "120 mg/5 ml", "Syrup", "Syrup", 28, 35),
    ("Ace", "Paracetamol", "Square Pharmaceuticals", "500 mg", "Tablet", "Tablet", 0.9, 1.2),
    ("Ace Plus", "Paracetamol + Caffeine", "Square Pharmaceuticals", "500 mg+65 mg", "Tablet", "Tablet", 2.0, 2.5),
    ("Seclo", "Omeprazole", "Square Pharmaceuticals", "20 mg", "Capsule", "Capsule", 4.2, 5.0),
    ("Losectil", "Omeprazole", "Eskayef Pharmaceuticals", "20 mg", "Capsule", "Capsule", 4.2, 5.0),
    ("Sergel", "Esomeprazole", "Healthcare Pharmaceuticals", "20 mg", "Capsule", "Capsule", 5.8, 7.0),
    ("Maxpro", "Esomeprazole", "Renata Limited", "20 mg", "Tablet", "Tablet", 5.8, 7.0),
    ("Nexum", "Esomeprazole", "Square Pharmaceuticals", "40 mg", "Tablet", "Tablet", 8.3, 10.0),
    ("Pantonix", "Pantoprazole", "Incepta Pharmaceuticals", "20 mg", "Tablet", "Tablet", 5.0, 6.0),
    ("Fexo", "Fexofenadine", "Square Pharmaceuticals", "120 mg", "Tablet", "Tablet", 7.5, 9.0),
    ("Alatrol", "Cetirizine", "Square Pharmaceuticals", "10 mg", "Tablet", "Tablet", 2.5, 3.0),
    ("Monas", "Montelukast", "ACME Laboratories", "10 mg", "Tablet", "Tablet", 13.0, 16.0),
    ("Zimax", "Azithromycin", "Square Pharmaceuticals", "500 mg", "Tablet", "Tablet", 33.0, 40.0),
    ("Azithrocin", "Azithromycin", "Beximco Pharmaceuticals", "500 mg", "Tablet", "Tablet", 33.0, 40.0),
    ("Cef-3", "Cefixime", "Square Pharmaceuticals", "200 mg", "Capsule", "Capsule", 33.0, 40.0),
    ("Ciprocin", "Ciprofloxacin", "Square Pharmaceuticals", "500 mg", "Tablet", "Tablet", 12.5, 15.0),
    ("Cefotil", "Cefuroxime", "Square Pharmaceuticals", "500 mg", "Tablet", "Tablet", 45.0, 55.0),
    ("Moxacil", "Amoxicillin", "Square Pharmaceuticals", "500 mg", "Capsule", "Capsule", 5.8, 7.0),
    ("Fluclox", "Flucloxacillin", "Beximco Pharmaceuticals", "500 mg", "Capsule", "Capsule", 9.0, 11.0),
    ("Filmet", "Metronidazole", "Beximco Pharmaceuticals", "400 mg", "Tablet", "Tablet", 1.6, 2.0),
    ("Amodis", "Metronidazole", "Square Pharmaceuticals", "400 mg", "Tablet", "Tablet", 1.6, 2.0),
    ("Osartil", "Losartan Potassium", "Incepta Pharmaceuticals", "50 mg", "Tablet", "Tablet", 8.3, 10.0),
    ("Angilock", "Losartan Potassium", "Square Pharmaceuticals", "50 mg", "Tablet", "Tablet", 8.3, 10.0),
    ("Camlodin", "Amlodipine", "Square Pharmaceuticals", "5 mg", "Tablet", "Tablet", 5.0, 6.0),
    ("Amdocal", "Amlodipine", "Beximco Pharmaceuticals", "5 mg", "Tablet", "Tablet", 5.0, 6.0),
    ("Bisocor", "Bisoprolol", "Square Pharmaceuticals", "2.5 mg", "Tablet", "Tablet", 6.6, 8.0),
    ("Atova", "Atorvastatin", "Beximco Pharmaceuticals", "10 mg", "Tablet", "Tablet", 10.0, 12.0),
    ("Rosutin", "Rosuvastatin", "Incepta Pharmaceuticals", "10 mg", "Tablet", "Tablet", 15.0, 18.0),
    ("Ecosprin", "Aspirin", "ACI Limited", "75 mg", "Tablet", "Tablet", 0.6, 0.8),
    ("Clopid", "Clopidogrel", "Square Pharmaceuticals", "75 mg", "Tablet", "Tablet", 8.3, 10.0),
    ("Comet", "Metformin", "Square Pharmaceuticals", "500 mg", "Tablet", "Tablet", 3.3, 4.0),
    ("Comet XR", "Metformin", "Square Pharmaceuticals", "1000 mg", "Tablet", "Tablet", 8.3, 10.0),
    ("Diamicron MR", "Gliclazide", "Servier Bangladesh", "60 mg", "Tablet", "Tablet", 11.5, 14.0),
    ("Linatab", "Linagliptin", "Incepta Pharmaceuticals", "5 mg", "Tablet", "Tablet", 38.0, 45.0),
    ("Empa", "Empagliflozin", "Beximco Pharmaceuticals", "10 mg", "Tablet", "Tablet", 42.0, 50.0),
    ("Mixtard 30", "Human Insulin (30/70)", "Novo Nordisk", "100 IU/ml", "Injection", "Injection", 420, 495),
    ("Thyrox", "Levothyroxine", "Square Pharmaceuticals", "50 mcg", "Tablet", "Tablet", 1.6, 2.0),
    ("Calbo-D", "Calcium + Vitamin D3", "Square Pharmaceuticals", "500 mg+200 IU", "Tablet", "Tablet", 8.3, 10.0),
    ("D-Rise", "Cholecalciferol", "Beximco Pharmaceuticals", "40000 IU", "Capsule", "Capsule", 33.0, 40.0),
    ("Neuro-B", "Vitamin B1+B6+B12", "Square Pharmaceuticals", "100/200/200 mcg", "Tablet", "Tablet", 6.6, 8.0),
    ("Bextram Gold", "Multivitamin & Multimineral", "Beximco Pharmaceuticals", "-", "Tablet", "Tablet", 8.3, 10.0),
    ("Folison", "Folic Acid", "Square Pharmaceuticals", "5 mg", "Tablet", "Tablet", 0.8, 1.0),
    ("Feofol", "Ferrous Fumarate + Folic Acid", "ACI Limited", "-", "Capsule", "Capsule", 2.9, 3.5),
    ("Entacyd Plus", "Antacid", "Square Pharmaceuticals", "200 ml", "Suspension", "Syrup", 85, 100),
    ("Flatameal DS", "Antacid + Simethicone", "Square Pharmaceuticals", "200 ml", "Suspension", "Syrup", 95, 115),
    ("Motigut", "Domperidone", "Square Pharmaceuticals", "10 mg", "Tablet", "Tablet", 2.5, 3.0),
    ("Emistat", "Ondansetron", "Incepta Pharmaceuticals", "8 mg", "Tablet", "Tablet", 12.5, 15.0),
    ("Orsaline-N", "Oral Rehydration Salt", "SMC Enterprise", "1 sachet", "Powder", "Sachet", 5.0, 6.0),
    ("Sultolin", "Salbutamol", "Square Pharmaceuticals", "2 mg/5 ml", "Syrup", "Syrup", 32, 40),
    ("Bexitrol F", "Salmeterol + Fluticasone", "Beximco Pharmaceuticals", "25/250 mcg", "Inhaler", "Inhaler", 610, 720),
    ("Azmasol", "Salbutamol", "Beximco Pharmaceuticals", "100 mcg", "Inhaler", "Inhaler", 220, 260),
    ("Doxiva", "Doxofylline", "Incepta Pharmaceuticals", "400 mg", "Tablet", "Tablet", 10.0, 12.0),
    ("Tusca", "Dextromethorphan + Guaifenesin", "Square Pharmaceuticals", "100 ml", "Syrup", "Syrup", 70, 85),
    ("Adovas", "Adhatoda vasica", "Square Pharmaceuticals", "100 ml", "Syrup", "Syrup", 60, 75),
    ("Rolac", "Ketorolac", "Renata Limited", "10 mg", "Tablet", "Tablet", 10.0, 12.0),
    ("Naprosyn", "Naproxen", "Radiant Pharmaceuticals", "500 mg", "Tablet", "Tablet", 10.0, 12.0),
    ("Clofenac", "Diclofenac Sodium", "Square Pharmaceuticals", "50 mg", "Tablet", "Tablet", 1.6, 2.0),
    ("Myolax", "Tolperisone", "Square Pharmaceuticals", "50 mg", "Tablet", "Tablet", 5.0, 6.0),
    ("Pregaba", "Pregabalin", "Incepta Pharmaceuticals", "75 mg", "Capsule", "Capsule", 16.5, 20.0),
    ("Disopan", "Clonazepam", "Incepta Pharmaceuticals", "0.5 mg", "Tablet", "Tablet", 5.0, 6.0),
    ("Sedil", "Diazepam", "Square Pharmaceuticals", "5 mg", "Tablet", "Tablet", 1.0, 1.2),
    ("Cortan", "Prednisolone", "Healthcare Pharmaceuticals", "5 mg", "Tablet", "Tablet", 0.8, 1.0),
    ("Oradexon", "Dexamethasone", "Organon Bangladesh", "0.5 mg", "Tablet", "Tablet", 0.6, 0.8),
    ("Flugal", "Fluconazole", "Square Pharmaceuticals", "150 mg", "Capsule", "Capsule", 25.0, 30.0),
    ("Betameson-N", "Betamethasone + Neomycin", "Square Pharmaceuticals", "15 g", "Cream", "Cream", 55, 65),
    ("Permisol", "Permethrin", "ACME Laboratories", "5% 30 g", "Cream", "Cream", 110, 130),
    ("Toxin", "Terbinafine", "Incepta Pharmaceuticals", "250 mg", "Tablet", "Tablet", 21.0, 25.0),
    ("Isotret", "Isotretinoin", "Beximco Pharmaceuticals", "20 mg", "Capsule", "Capsule", 33.0, 40.0),
    ("Ceftron", "Ceftriaxone", "Square Pharmaceuticals", "1 g", "Injection", "Injection", 160, 190),
    ("Meronem", "Meropenem", "Square Pharmaceuticals", "1 g", "Injection", "Injection", 1150, 1350),
    ("Nexum IV", "Esomeprazole", "Square Pharmaceuticals", "40 mg", "Injection", "Injection", 105, 125),
    ("Normal Saline", "Sodium Chloride 0.9%", "Beximco Pharmaceuticals", "1000 ml", "IV Fluid", "Infusion", 80, 95),
    ("Dextrose 5%", "Dextrose", "Opsonin Pharma", "1000 ml", "IV Fluid", "Infusion", 80, 95),
    ("Hartmann", "Compound Sodium Lactate", "Beximco Pharmaceuticals", "1000 ml", "IV Fluid", "Infusion", 90, 110),
    ("Tamen", "Tamsulosin", "Incepta Pharmaceuticals", "0.4 mg", "Capsule", "Capsule", 10.0, 12.0),
    ("Uromax", "Solifenacin", "Square Pharmaceuticals", "5 mg", "Tablet", "Tablet", 16.5, 20.0),
    ("Lasix", "Furosemide", "Sanofi Bangladesh", "40 mg", "Tablet", "Tablet", 1.0, 1.2),
    ("Spirocard", "Spironolactone", "Square Pharmaceuticals", "25 mg", "Tablet", "Tablet", 4.2, 5.0),
    ("Nitrocard", "Glyceryl Trinitrate", "Square Pharmaceuticals", "2.6 mg", "Tablet", "Tablet", 3.3, 4.0),
    ("Duphaston", "Dydrogesterone", "Abbott Bangladesh", "10 mg", "Tablet", "Tablet", 63.0, 75.0),
    ("Ovofol", "Folic Acid + Iron", "Square Pharmaceuticals", "-", "Tablet", "Tablet", 2.5, 3.0),
    ("Femicon", "Ethinylestradiol + Levonorgestrel", "Renata Limited", "-", "Tablet", "Tablet", 1.3, 1.5),
    ("Zinc B", "Zinc Sulphate", "Square Pharmaceuticals", "20 mg", "Tablet", "Tablet", 1.6, 2.0),
    ("Ambrox", "Ambroxol", "Square Pharmaceuticals", "100 ml", "Syrup", "Syrup", 45, 55),
    ("Tofen", "Ketotifen", "Beximco Pharmaceuticals", "1 mg", "Tablet", "Tablet", 2.5, 3.0),
    ("Antiva", "Acyclovir", "Square Pharmaceuticals", "400 mg", "Tablet", "Tablet", 12.5, 15.0),
    ("Albendazole", "Albendazole", "Square Pharmaceuticals", "400 mg", "Tablet", "Tablet", 2.9, 3.5),
    ("Cholgel", "Ursodeoxycholic Acid", "Square Pharmaceuticals", "300 mg", "Tablet", "Tablet", 21.0, 25.0),
    ("Lacsun", "Lactulose", "Square Pharmaceuticals", "100 ml", "Syrup", "Syrup", 125, 150),
    ("Normens", "Norethisterone", "Square Pharmaceuticals", "5 mg", "Tablet", "Tablet", 4.2, 5.0),
    ("Olmesan", "Olmesartan", "Beximco Pharmaceuticals", "20 mg", "Tablet", "Tablet", 10.0, 12.0),
    ("Sitamet", "Sitagliptin + Metformin", "Square Pharmaceuticals", "50/500 mg", "Tablet", "Tablet", 21.0, 25.0),
    ("Tears Naturale", "Hypromellose", "Novartis Bangladesh", "10 ml", "Eye Drop", "Drops", 250, 295),
    ("Moxiflox", "Moxifloxacin", "Square Pharmaceuticals", "0.5% 5 ml", "Eye Drop", "Drops", 140, 165),
    ("Otosporin", "Polymyxin B + Neomycin + HC", "GSK Bangladesh", "5 ml", "Ear Drop", "Drops", 85, 100),
    ("Xylocaine", "Lidocaine", "AstraZeneca Bangladesh", "2% 30 ml", "Injection", "Injection", 85, 100),
]

# Prescription templates per department: (complaint, hpi, exam, diagnosis, [rx...], [investigations...], advice)
# rx: (brand, dose, frequency, duration, timing)
RX_TEMPLATES = {
    "MED": [
        ("Fever for 3 days with body ache", "High grade fever, intermittent, with headache and myalgia. No rash, no bleeding.", "Temp 102°F, throat congested, no lymphadenopathy.", "Acute febrile illness (r/o dengue)",
         [("Napa", "2 tab", "1+1+1", "5 days", "After meal"), ("Fexo", "1 tab", "0+0+1", "7 days", "After meal")], ["Complete Blood Count", "Dengue NS1 Antigen", "SGPT"], "Plenty of oral fluids. Avoid NSAIDs. Report immediately if bleeding or abdominal pain."),
        ("Burning epigastric pain, sour belching", "Recurrent epigastric pain for 2 months, worse after spicy food. No haematemesis.", "Mild epigastric tenderness.", "Acid peptic disease",
         [("Sergel", "1 cap", "1+0+1", "1 month", "Before meal"), ("Flatameal DS", "2 tsf", "1+1+1", "14 days", "After meal")], ["Ultrasonography of Whole Abdomen"], "Avoid oily/spicy food, smoking and late-night meals."),
        ("Cough and cold for 1 week", "Productive cough with low grade fever and nasal discharge.", "Chest clear, throat congested.", "Upper respiratory tract infection",
         [("Zimax", "1 tab", "1+0+0", "5 days", "Before meal"), ("Tusca", "2 tsf", "1+1+1", "7 days", "After meal"), ("Fexo", "1 tab", "0+0+1", "7 days", "After meal")], ["Complete Blood Count", "Chest X-Ray (PA View)"], "Steam inhalation twice daily. Warm saline gargle."),
        ("Loose motion 5-6 times since yesterday", "Watery stool without blood, mild abdominal cramp.", "Mild dehydration, abdomen soft.", "Acute gastroenteritis",
         [("Orsaline-N", "1 sachet", "after each loose motion", "3 days", ""), ("Filmet", "1 tab", "1+1+1", "5 days", "After meal"), ("Zinc B", "1 tab", "1+0+0", "10 days", "After meal")], ["Stool Routine Examination"], "Take saline after each stool. Eat soft rice and banana."),
        ("Weakness and joint pain", "Generalised weakness for 1 month, knee pain on climbing stairs.", "Pallor +, knee crepitus.", "Iron deficiency anaemia with osteoarthritis",
         [("Feofol", "1 cap", "0+1+0", "3 months", "After meal"), ("Calbo-D", "1 tab", "0+0+1", "3 months", "After meal")], ["Complete Blood Count", "Serum Ferritin", "Serum Vitamin D"], "Iron rich food, regular walking."),
        ("Typhoid-like fever for 7 days", "Continuous fever, loss of appetite, constipation.", "Coated tongue, mild hepatomegaly.", "Enteric fever",
         [("Cef-3", "1 cap", "1+0+1", "14 days", "After meal"), ("Napa", "2 tab", "1+1+1", "5 days", "After meal")], ["Blood Culture & Sensitivity", "Widal Test", "Complete Blood Count"], "Boiled water, soft diet, complete the antibiotic course."),
    ],
    "CARD": [
        ("Chest pain on exertion", "Central chest tightness on walking 200 m, relieved by rest, 3 weeks.", "BP 150/95 mmHg, HS normal.", "Stable angina with hypertension",
         [("Ecosprin", "1 tab", "0+1+0", "Continue", "After meal"), ("Atova", "1 tab", "0+0+1", "Continue", "After meal"), ("Bisocor", "1 tab", "1+0+0", "Continue", "After meal"), ("Nitrocard", "1 tab", "1+0+1", "1 month", "Before meal")], ["ECG (12 Lead)", "Echocardiography (Colour Doppler)", "Lipid Profile", "Troponin I"], "Low salt, low fat diet. Avoid heavy exertion. Come to emergency if chest pain >15 minutes."),
        ("Headache and high blood pressure", "Known hypertensive, irregular medication, occipital headache.", "BP 170/100 mmHg.", "Uncontrolled essential hypertension",
         [("Osartil", "1 tab", "1+0+0", "Continue", "After meal"), ("Camlodin", "1 tab", "0+0+1", "Continue", "After meal")], ["Serum Creatinine", "Serum Electrolytes", "ECG (12 Lead)", "Urine Routine Examination"], "Salt restriction (<5 g/day), daily BP chart, walk 30 minutes."),
        ("Palpitation and breathlessness", "Episodes of palpitation with exertional dyspnoea for 2 months.", "Pulse irregular 104/min, mild pedal oedema.", "Atrial fibrillation with heart failure",
         [("Bisocor", "1 tab", "1+0+0", "Continue", "After meal"), ("Lasix", "1 tab", "1+0+0", "1 month", "After meal"), ("Spirocard", "1 tab", "1+0+0", "1 month", "After meal")], ["Echocardiography (Colour Doppler)", "ECG (12 Lead)", "TSH", "Serum Electrolytes"], "Fluid restriction 1.5 L/day, daily weight."),
    ],
    "GYN": [
        ("Routine antenatal check-up, 24 weeks", "G2P1, 24 weeks pregnancy, no complaint, fetal movement present.", "BP 110/70, FH 24 wks, FHS present.", "Normal pregnancy (24 weeks)",
         [("Ovofol", "1 tab", "0+1+0", "Continue", "After meal"), ("Calbo-D", "1 tab", "0+0+1", "Continue", "After meal")], ["Ultrasonography of Pregnancy Profile", "Complete Blood Count", "Oral Glucose Tolerance Test", "Urine Routine Examination"], "Adequate rest, nutritious food, come immediately if bleeding or reduced fetal movement."),
        ("Irregular menstruation", "Irregular cycle for 6 months with weight gain and acne.", "BMI 29, hirsutism +.", "Polycystic ovarian syndrome",
         [("Comet", "1 tab", "1+0+1", "3 months", "After meal"), ("Normens", "1 tab", "1+0+1", "10 days", "After meal")], ["Ultrasonography of Lower Abdomen", "TSH", "Serum Prolactin"], "Weight reduction, regular exercise."),
        ("Lower abdominal pain with white discharge", "Pain lower abdomen and foul smelling discharge for 2 weeks.", "Tenderness in both iliac fossae.", "Pelvic inflammatory disease",
         [("Ciprocin", "1 tab", "1+0+1", "14 days", "After meal"), ("Amodis", "1 tab", "1+1+1", "14 days", "After meal"), ("Flugal", "1 cap", "stat", "1 day", "After meal")], ["Ultrasonography of Lower Abdomen", "Urine Routine Examination"], "Partner treatment advised. Maintain hygiene."),
    ],
    "PED": [
        ("Fever and cough in a child", "3 year old with fever and cough for 4 days, feeding less.", "Temp 101°F, RR 34/min, mild wheeze.", "Acute bronchiolitis",
         [("Napa Syrup", "1.5 tsf", "1+1+1", "5 days", "After meal"), ("Sultolin", "1 tsf", "1+1+1", "5 days", "After meal"), ("Ambrox", "1 tsf", "1+1+1", "5 days", "After meal")], ["Complete Blood Count"], "Continue breastfeeding/feeding, nebulisation if breathing difficulty."),
        ("Loose stool in a child", "18 month old with loose stool 6-7 times/day for 2 days.", "Some dehydration, sunken eyes.", "Acute watery diarrhoea with some dehydration",
         [("Orsaline-N", "1/2 sachet", "after each loose motion", "3 days", ""), ("Zinc B", "1/2 tab", "1+0+0", "10 days", "After meal")], ["Stool Routine Examination"], "Continue feeding, ORS after every stool."),
        ("Poor weight gain", "Child not gaining weight, picky eater.", "Weight below 3rd centile.", "Moderate acute malnutrition",
         [("Bextram Gold", "1 tsf", "0+1+0", "2 months", "After meal"), ("Albendazole", "1 tab", "stat", "1 day", "At bedtime")], ["Complete Blood Count", "Stool Routine Examination"], "Balanced home-made diet, growth monitoring monthly."),
    ],
    "ORTH": [
        ("Low back pain", "Low back pain for 3 months radiating to left leg.", "SLR positive at 45° left.", "Prolapsed lumbar intervertebral disc (L4-L5)",
         [("Naprosyn", "1 tab", "1+0+1", "10 days", "After meal"), ("Myolax", "1 tab", "1+0+1", "10 days", "After meal"), ("Pregaba", "1 cap", "0+0+1", "1 month", "At bedtime"), ("Sergel", "1 cap", "1+0+1", "10 days", "Before meal")], ["MRI of Lumbosacral Spine", "X-Ray Lumbosacral Spine (B/V)"], "Firm bed, avoid forward bending and lifting heavy weight. Physiotherapy."),
        ("Knee pain", "Bilateral knee pain for 1 year, worse on stairs.", "Crepitus, mild effusion.", "Bilateral primary osteoarthritis knee",
         [("Clofenac", "1 tab", "1+0+1", "7 days", "After meal"), ("Calbo-D", "1 tab", "0+0+1", "3 months", "After meal")], ["X-Ray Both Knee (B/V)", "Serum Uric Acid"], "Weight reduction, quadriceps exercise, avoid squatting."),
    ],
    "SURG": [
        ("Pain right upper abdomen after fatty meal", "Recurrent RUQ pain for 6 months with nausea.", "Murphy's sign positive.", "Symptomatic cholelithiasis",
         [("Rolac", "1 tab", "1+0+1", "5 days", "After meal"), ("Sergel", "1 cap", "1+0+1", "14 days", "Before meal")], ["Ultrasonography of Whole Abdomen", "Liver Function Test", "Complete Blood Count"], "Laparoscopic cholecystectomy advised. Low fat diet."),
        ("Swelling in groin", "Reducible swelling in right groin for 1 year, increases on coughing.", "Cough impulse positive.", "Right inguinal hernia",
         [("Napa", "1 tab", "1+1+1", "3 days", "After meal")], ["Complete Blood Count", "Random Blood Sugar", "Chest X-Ray (PA View)", "ECG (12 Lead)"], "Elective hernioplasty advised. Avoid heavy lifting."),
    ],
    "ENT": [
        ("Ear pain and discharge", "Left ear pain and discharge for 1 week after URTI.", "Left TM congested with discharge.", "Acute otitis media (left)",
         [("Moxacil", "1 cap", "1+1+1", "7 days", "After meal"), ("Otosporin", "3 drops", "1+1+1", "7 days", ""), ("Napa", "1 tab", "1+1+1", "3 days", "After meal")], [], "Keep ear dry. Do not use cotton buds."),
        ("Sore throat and difficulty swallowing", "Sore throat with fever for 3 days.", "Tonsils enlarged with exudate.", "Acute tonsillitis",
         [("Fluclox", "1 cap", "1+1+1+1", "7 days", "Before meal"), ("Napa", "2 tab", "1+1+1", "5 days", "After meal")], ["Complete Blood Count"], "Warm saline gargle, soft diet."),
    ],
    "DERM": [
        ("Itchy skin lesions", "Intense itching at night, family members also affected.", "Papules in finger webs and wrist.", "Scabies",
         [("Permisol", "apply", "once at night", "Repeat after 7 days", ""), ("Alatrol", "1 tab", "0+0+1", "14 days", "After meal")], [], "Treat all family members together. Wash clothes in hot water."),
        ("Ring-shaped itchy rash", "Itchy circular rash in groin and waist for 1 month.", "Annular scaly lesions with active border.", "Tinea corporis et cruris",
         [("Toxin", "1 tab", "1+0+0", "3 weeks", "After meal"), ("Fexo", "1 tab", "0+0+1", "14 days", "After meal")], [], "Keep area dry, wear cotton clothes, do not share towels."),
        ("Pimples on face", "Acne for 2 years, worse before menstruation.", "Comedones and inflammatory papules.", "Acne vulgaris (moderate)",
         [("Isotret", "1 cap", "0+0+1", "2 months", "After meal")], ["Liver Function Test", "Lipid Profile"], "Avoid oily cosmetics, do not squeeze pimples."),
    ],
    "NEUR": [
        ("Recurrent headache", "Throbbing unilateral headache with nausea, photophobia, 2-3 times/month.", "Neurological exam normal.", "Migraine without aura",
         [("Naprosyn", "1 tab", "SOS", "As needed", "After meal"), ("Disopan", "1/2 tab", "0+0+1", "1 month", "At bedtime")], ["CT Scan of Brain"], "Regular sleep, avoid triggers, headache diary."),
        ("Weakness of right side of body", "Sudden right-sided weakness 2 weeks ago, now improving.", "Power 4/5 right side.", "Ischaemic stroke (recovering)",
         [("Ecosprin", "1 tab", "0+1+0", "Continue", "After meal"), ("Atova", "1 tab", "0+0+1", "Continue", "After meal"), ("Osartil", "1 tab", "1+0+0", "Continue", "After meal")], ["MRI of Brain", "Lipid Profile", "HbA1c"], "Physiotherapy daily, strict BP and sugar control."),
    ],
    "EYE": [
        ("Redness and watering of both eyes", "Red sticky eyes for 3 days.", "Conjunctival congestion, discharge.", "Acute bacterial conjunctivitis",
         [("Moxiflox", "1 drop", "4 times daily", "7 days", "")], [], "Do not rub eyes, wash hands frequently."),
        ("Gradual blurring of vision", "Painless gradual vision loss in left eye for 1 year.", "Lens opacity left eye.", "Senile cataract (left eye)",
         [("Tears Naturale", "1 drop", "1+1+1", "1 month", "")], ["Random Blood Sugar", "Blood Pressure Monitoring", "ECG (12 Lead)"], "Phaco surgery with IOL advised."),
    ],
    "DENT": [
        ("Toothache", "Severe pain in lower right molar for 3 days.", "Deep caries 46, tender on percussion.", "Acute irreversible pulpitis (46)",
         [("Moxacil", "1 cap", "1+1+1", "5 days", "After meal"), ("Filmet", "1 tab", "1+1+1", "5 days", "After meal"), ("Rolac", "1 tab", "1+0+1", "3 days", "After meal")], ["Dental X-Ray (OPG)"], "Root canal treatment advised."),
    ],
    "URO": [
        ("Pain in flank radiating to groin", "Colicky right flank pain with burning micturition.", "Right renal angle tenderness.", "Right ureteric calculus",
         [("Rolac", "1 tab", "1+0+1", "5 days", "After meal"), ("Tamen", "1 cap", "0+0+1", "1 month", "At bedtime")], ["Ultrasonography of KUB", "Urine Routine Examination", "Serum Creatinine"], "Drink 3 litres water daily."),
        ("Frequent urination at night", "Increased frequency and poor stream for 6 months.", "DRE: prostate grade II enlarged.", "Benign prostatic hyperplasia",
         [("Tamen", "1 cap", "0+0+1", "3 months", "At bedtime")], ["Ultrasonography of KUB with PVR", "Serum PSA", "Urine Routine Examination"], "Avoid fluid intake 2 hours before sleep."),
    ],
    "NEPH": [
        ("Swelling of legs and face", "Puffiness of face and leg swelling for 1 month, frothy urine.", "Pedal oedema ++.", "Nephrotic syndrome",
         [("Cortan", "4 tab", "1+0+0", "4 weeks", "After meal"), ("Lasix", "1 tab", "1+0+0", "2 weeks", "After meal"), ("Sergel", "1 cap", "1+0+0", "1 month", "Before meal")], ["Urine Routine Examination", "Serum Creatinine", "Serum Albumin", "Lipid Profile"], "Salt restriction, daily urine protein dipstick."),
        ("Known kidney disease follow-up", "CKD stage 3, diabetic and hypertensive.", "BP 140/90, mild pallor.", "Chronic kidney disease stage 3",
         [("Olmesan", "1 tab", "1+0+0", "Continue", "After meal"), ("Calbo-D", "1 tab", "0+0+1", "Continue", "After meal")], ["Serum Creatinine", "Serum Electrolytes", "Complete Blood Count", "Urine for ACR"], "Low protein, low potassium diet."),
    ],
    "GAST": [
        ("Yellow discoloration of eyes", "Jaundice, anorexia and nausea for 10 days.", "Icterus ++, tender hepatomegaly.", "Acute viral hepatitis",
         [("Motigut", "1 tab", "1+1+1", "7 days", "Before meal"), ("Lacsun", "2 tsf", "0+0+1", "14 days", "At bedtime")], ["Liver Function Test", "HBsAg (ICT)", "Anti-HEV IgM", "Prothrombin Time"], "Rest, normal diet, avoid paracetamol excess."),
        ("Recurrent abdominal pain with altered bowel habit", "Lower abdominal pain relieved by defecation, bloating.", "Abdomen soft, mild tenderness.", "Irritable bowel syndrome",
         [("Sergel", "1 cap", "1+0+0", "1 month", "Before meal"), ("Disopan", "1/2 tab", "0+0+1", "1 month", "At bedtime")], ["Stool Routine Examination", "Ultrasonography of Whole Abdomen"], "Avoid milk and spicy food, regular meals."),
    ],
    "ENDO": [
        ("Diabetes follow-up", "Type 2 DM for 5 years, irregular sugar control.", "BP 130/80, foot exam normal.", "Type 2 diabetes mellitus (uncontrolled)",
         [("Comet XR", "1 tab", "0+0+1", "Continue", "After meal"), ("Linatab", "1 tab", "1+0+0", "Continue", "Before meal"), ("Atova", "1 tab", "0+0+1", "Continue", "After meal")], ["HbA1c", "Fasting Blood Sugar", "Lipid Profile", "Serum Creatinine", "Urine for ACR"], "Diabetic diet chart, 45 minutes walk, foot care."),
        ("Weight gain and tiredness", "Fatigue, cold intolerance and constipation for 4 months.", "Dry skin, pulse 58/min.", "Primary hypothyroidism",
         [("Thyrox", "1 tab", "1+0+0", "Continue", "Empty stomach")], ["TSH", "Free T4"], "Take thyroxine empty stomach 30 minutes before breakfast."),
        ("Excessive thirst and urination", "Polyuria and polydipsia with weight loss for 2 months.", "BMI 23, RBS 16.4 mmol/L.", "Newly diagnosed type 2 diabetes mellitus",
         [("Comet", "1 tab", "1+0+1", "Continue", "After meal"), ("Diamicron MR", "1 tab", "1+0+0", "Continue", "Before meal")], ["HbA1c", "Fasting Blood Sugar", "Lipid Profile", "Serum Creatinine"], "Diabetes education class, self-monitoring of blood glucose."),
    ],
    "CHST": [
        ("Breathlessness and wheeze", "Recurrent breathlessness at night, worse in winter.", "Bilateral rhonchi.", "Bronchial asthma (moderate persistent)",
         [("Bexitrol F", "2 puffs", "1+0+1", "Continue", "Gargle after use"), ("Monas", "1 tab", "0+0+1", "3 months", "At bedtime"), ("Azmasol", "2 puffs", "SOS", "As needed", "")], ["Chest X-Ray (PA View)", "Complete Blood Count", "Spirometry"], "Avoid dust and smoke. Correct inhaler technique."),
        ("Chronic cough with weight loss", "Cough for 6 weeks with evening fever and night sweats.", "Crepitations right upper zone.", "Pulmonary tuberculosis (suspected)",
         [("Napa", "1 tab", "1+1+1", "5 days", "After meal")], ["Sputum for AFB / GeneXpert", "Chest X-Ray (PA View)", "Complete Blood Count", "ESR"], "Cover mouth while coughing, refer to DOTS centre after confirmation."),
    ],
    "PSY": [
        ("Low mood and sleep disturbance", "Persistent sadness, loss of interest, poor sleep for 3 months.", "Depressed affect, no suicidal ideation.", "Major depressive disorder (moderate)",
         [("Disopan", "1/2 tab", "0+0+1", "2 weeks", "At bedtime")], ["TSH"], "Psychotherapy sessions, regular sleep routine, family support."),
    ],
}
FOLLOW_UP_DAYS = [7, 10, 14, 15, 30, 30, 60, 90]

# Lab/radiology catalogue: (name, code, service_area, category, specimen, price, tat, room, analytes)
# analytes: (name, unit, low, high) ; low/high None -> qualitative
LAB_TESTS = [
    ("Complete Blood Count", "CBC", "laboratory", "Hematology", "Whole blood (EDTA)", 400, "4 hours", "Lab-101",
     [("Haemoglobin", "g/dL", 12.0, 16.0), ("Total WBC Count", "x10^9/L", 4.0, 11.0), ("Neutrophils", "%", 40, 75), ("Lymphocytes", "%", 20, 45), ("Platelet Count", "x10^9/L", 150, 450), ("ESR", "mm/1st hr", 0, 20)]),
    ("ESR", "ESR", "laboratory", "Hematology", "Whole blood (Citrate)", 150, "2 hours", "Lab-101", [("ESR", "mm/1st hr", 0, 20)]),
    ("Random Blood Sugar", "RBS", "laboratory", "Biochemistry", "Plasma (Fluoride)", 150, "1 hour", "Lab-102", [("Glucose (Random)", "mmol/L", 3.9, 7.8)]),
    ("Fasting Blood Sugar", "FBS", "laboratory", "Biochemistry", "Plasma (Fluoride)", 150, "1 hour", "Lab-102", [("Glucose (Fasting)", "mmol/L", 3.9, 6.1)]),
    ("Oral Glucose Tolerance Test", "OGTT", "laboratory", "Biochemistry", "Plasma (Fluoride)", 450, "3 hours", "Lab-102", [("Fasting Glucose", "mmol/L", 3.9, 5.1), ("2 hr Glucose", "mmol/L", 3.9, 8.5)]),
    ("HbA1c", "HBA1C", "laboratory", "Biochemistry", "Whole blood (EDTA)", 1200, "6 hours", "Lab-102", [("HbA1c", "%", 4.0, 5.6)]),
    ("Lipid Profile", "LIPID", "laboratory", "Biochemistry", "Serum (fasting)", 1200, "6 hours", "Lab-102",
     [("Total Cholesterol", "mg/dL", 0, 200), ("Triglycerides", "mg/dL", 0, 150), ("HDL Cholesterol", "mg/dL", 40, 60), ("LDL Cholesterol", "mg/dL", 0, 100)]),
    ("Serum Creatinine", "CREAT", "laboratory", "Biochemistry", "Serum", 400, "4 hours", "Lab-102", [("Creatinine", "mg/dL", 0.6, 1.2)]),
    ("Serum Electrolytes", "ELEC", "laboratory", "Biochemistry", "Serum", 900, "4 hours", "Lab-102",
     [("Sodium", "mmol/L", 135, 145), ("Potassium", "mmol/L", 3.5, 5.1), ("Chloride", "mmol/L", 98, 107), ("Bicarbonate", "mmol/L", 22, 29)]),
    ("SGPT", "ALT", "laboratory", "Biochemistry", "Serum", 400, "4 hours", "Lab-102", [("ALT (SGPT)", "U/L", 0, 41)]),
    ("Liver Function Test", "LFT", "laboratory", "Biochemistry", "Serum", 1500, "6 hours", "Lab-102",
     [("Serum Bilirubin (Total)", "mg/dL", 0.2, 1.2), ("ALT (SGPT)", "U/L", 0, 41), ("AST (SGOT)", "U/L", 0, 40), ("Alkaline Phosphatase", "U/L", 40, 129), ("Serum Albumin", "g/dL", 3.5, 5.2)]),
    ("Serum Uric Acid", "URIC", "laboratory", "Biochemistry", "Serum", 400, "4 hours", "Lab-102", [("Uric Acid", "mg/dL", 3.4, 7.0)]),
    ("Serum Albumin", "ALB", "laboratory", "Biochemistry", "Serum", 400, "4 hours", "Lab-102", [("Albumin", "g/dL", 3.5, 5.2)]),
    ("TSH", "TSH", "laboratory", "Immunology & Hormone", "Serum", 900, "8 hours", "Lab-103", [("TSH", "mIU/L", 0.4, 4.2)]),
    ("Free T4", "FT4", "laboratory", "Immunology & Hormone", "Serum", 900, "8 hours", "Lab-103", [("Free T4", "ng/dL", 0.9, 1.7)]),
    ("Serum Prolactin", "PRL", "laboratory", "Immunology & Hormone", "Serum", 1200, "8 hours", "Lab-103", [("Prolactin", "ng/mL", 4.8, 23.3)]),
    ("Serum Vitamin D", "VITD", "laboratory", "Immunology & Hormone", "Serum", 3000, "24 hours", "Lab-103", [("25-OH Vitamin D", "ng/mL", 30, 100)]),
    ("Serum Ferritin", "FERR", "laboratory", "Immunology & Hormone", "Serum", 1300, "8 hours", "Lab-103", [("Ferritin", "ng/mL", 13, 150)]),
    ("Serum PSA", "PSA", "laboratory", "Immunology & Hormone", "Serum", 1500, "8 hours", "Lab-103", [("Total PSA", "ng/mL", 0, 4.0)]),
    ("Troponin I", "TROP", "laboratory", "Immunology & Hormone", "Serum", 1500, "2 hours", "Lab-103", [("Troponin I", "ng/mL", 0, 0.04)]),
    ("CRP", "CRP", "laboratory", "Immunology & Hormone", "Serum", 600, "4 hours", "Lab-103", [("C-Reactive Protein", "mg/L", 0, 6)]),
    ("Dengue NS1 Antigen", "NS1", "laboratory", "Serology", "Serum", 500, "2 hours", "Lab-103", [("Dengue NS1 Ag", "", None, None)]),
    ("Widal Test", "WIDAL", "laboratory", "Serology", "Serum", 400, "4 hours", "Lab-103", [("S. Typhi O", "titre", None, None), ("S. Typhi H", "titre", None, None)]),
    ("HBsAg (ICT)", "HBSAG", "laboratory", "Serology", "Serum", 500, "2 hours", "Lab-103", [("HBsAg", "", None, None)]),
    ("Anti-HEV IgM", "HEV", "laboratory", "Serology", "Serum", 1500, "8 hours", "Lab-103", [("Anti-HEV IgM", "", None, None)]),
    ("Blood Grouping & Rh Typing", "BG", "laboratory", "Hematology", "Whole blood (EDTA)", 150, "1 hour", "Lab-101", [("Blood Group", "", None, None)]),
    ("Prothrombin Time", "PT", "laboratory", "Hematology", "Plasma (Citrate)", 700, "4 hours", "Lab-101", [("PT", "seconds", 11, 13.5), ("INR", "", 0.8, 1.2)]),
    ("Urine Routine Examination", "URE", "laboratory", "Clinical Pathology", "Urine", 250, "2 hours", "Lab-104", [("Pus Cells", "/HPF", 0, 5), ("RBC", "/HPF", 0, 2), ("Albumin", "", None, None), ("Sugar", "", None, None)]),
    ("Urine for ACR", "UACR", "laboratory", "Biochemistry", "Urine (spot)", 900, "6 hours", "Lab-102", [("Albumin Creatinine Ratio", "mg/g", 0, 30)]),
    ("Stool Routine Examination", "SRE", "laboratory", "Clinical Pathology", "Stool", 250, "2 hours", "Lab-104", [("Consistency", "", None, None), ("Ova/Cyst", "", None, None), ("Pus Cells", "/HPF", 0, 5)]),
    ("Blood Culture & Sensitivity", "BCS", "laboratory", "Microbiology", "Blood (culture bottle)", 1200, "72 hours", "Lab-105", [("Culture Result", "", None, None)]),
    ("Sputum for AFB / GeneXpert", "AFB", "laboratory", "Microbiology", "Sputum", 800, "24 hours", "Lab-105", [("AFB", "", None, None)]),
]
RADIOLOGY_TESTS = [
    ("Chest X-Ray (PA View)", "XR-CHEST", "X-ray", "chest", 500, "1 hour", "Rad-01"),
    ("X-Ray Lumbosacral Spine (B/V)", "XR-LSS", "X-ray", "lumbosacral spine", 900, "1 hour", "Rad-01"),
    ("X-Ray Both Knee (B/V)", "XR-KNEE", "X-ray", "both knees", 900, "1 hour", "Rad-01"),
    ("Dental X-Ray (OPG)", "XR-OPG", "X-ray", "jaw", 700, "1 hour", "Rad-01"),
    ("Ultrasonography of Whole Abdomen", "USG-WA", "Ultrasound", "abdomen", 2500, "2 hours", "Rad-03"),
    ("Ultrasonography of Lower Abdomen", "USG-LA", "Ultrasound", "pelvis", 1500, "2 hours", "Rad-03"),
    ("Ultrasonography of KUB", "USG-KUB", "Ultrasound", "kidney, ureter, bladder", 1500, "2 hours", "Rad-03"),
    ("Ultrasonography of KUB with PVR", "USG-KUBPVR", "Ultrasound", "kidney, bladder, prostate", 1800, "2 hours", "Rad-03"),
    ("Ultrasonography of Pregnancy Profile", "USG-PREG", "Ultrasound", "gravid uterus", 1800, "2 hours", "Rad-03"),
    ("CT Scan of Brain", "CT-BRAIN", "CT", "brain", 4500, "4 hours", "Rad-05"),
    ("MRI of Brain", "MRI-BRAIN", "MRI", "brain", 9000, "24 hours", "Rad-06"),
    ("MRI of Lumbosacral Spine", "MRI-LSS", "MRI", "lumbosacral spine", 9000, "24 hours", "Rad-06"),
    ("ECG (12 Lead)", "ECG", "ECG", "heart", 400, "30 minutes", "Card-01"),
    ("Echocardiography (Colour Doppler)", "ECHO", "Echo", "heart", 2500, "2 hours", "Card-02"),
    ("Spirometry", "PFT", "PFT", "lungs", 1200, "1 hour", "Chest-01"),
    ("Blood Pressure Monitoring", "ABPM", "Monitoring", "cardiovascular", 1500, "24 hours", "Card-01"),
]
RADIOLOGY_FINDINGS = {
    "X-ray": ("Bony thorax intact. No active parenchymal lesion seen. Cardiac shadow within normal limit.", "No radiological abnormality detected."),
    "Ultrasound": ("Liver normal in size with homogenous echotexture. Gall bladder, pancreas, spleen and kidneys appear normal.", "Normal study."),
    "CT": ("No intracranial haemorrhage, mass effect or midline shift. Ventricles normal.", "No acute intracranial abnormality."),
    "MRI": ("Disc desiccation with posterior bulge at L4-L5 indenting thecal sac.", "Degenerative disc disease at L4-L5."),
    "ECG": ("Sinus rhythm, rate 78/min, normal axis, no ST-T changes.", "Normal ECG."),
    "Echo": ("LV size normal, EF 60%, no RWMA, valves normal.", "Normal echocardiogram."),
    "PFT": ("FEV1/FVC 0.68 with 14% reversibility after bronchodilator.", "Reversible obstructive airway disease."),
    "Monitoring": ("Average day-time BP 142/90 mmHg, night-time dipping blunted.", "Ambulatory hypertension."),
}

OTHER_SERVICES = [
    # (code, name, source_module, price, department)
    ("ADM-REG", "Patient Registration Fee", "custom", 50, "Administration"),
    ("ADM-CARD", "Health Card", "custom", 100, "Administration"),
    ("ER-CONS", "Emergency Consultation", "custom", 500, "Emergency"),
    ("ER-DRESS", "Wound Dressing", "custom", 300, "Emergency"),
    ("ER-NEB", "Nebulization", "custom", 150, "Emergency"),
    ("ER-STITCH", "Suturing (per stitch)", "custom", 200, "Emergency"),
    ("IPD-NURS", "Nursing Care (per day)", "ipd", 500, "Nursing"),
    ("IPD-DRV", "Doctor Visit (Indoor)", "ipd", 1000, "Clinical"),
    ("IPD-O2", "Oxygen (per hour)", "ipd", 100, "Nursing"),
    ("IPD-SERV", "Service Charge", "ipd", 1000, "Administration"),
    ("PROC-ENDO", "Upper GI Endoscopy", "custom", 3500, "Gastroenterology"),
    ("PROC-COLO", "Colonoscopy", "custom", 6000, "Gastroenterology"),
    ("PROC-DIAL", "Haemodialysis (per session)", "custom", 3500, "Nephrology"),
    ("PROC-PHYS", "Physiotherapy (per session)", "custom", 500, "Orthopaedics"),
    ("AMB-DHAKA", "Ambulance (within Dhaka)", "custom", 2500, "Transport"),
    ("DIET-CAB", "Cabin Diet (per day)", "catering", 600, "Catering"),
]

WARDS = [
    # (ward, prefix, bed_type, count, daily rate)
    ("General Ward (Male)", "GM", "General", 40, 1200),
    ("General Ward (Female)", "GF", "General", 40, 1200),
    ("Paediatric Ward", "PW", "Pediatric", 20, 1500),
    ("Maternity Ward", "MW", "Maternity", 20, 1800),
    ("Cabin (Standard)", "CS", "Cabin", 24, 4500),
    ("Cabin (Deluxe)", "CD", "Cabin", 10, 7500),
    ("ICU", "ICU", "ICU", 12, 15000),
    ("CCU", "CCU", "CCU", 8, 12000),
    ("HDU", "HDU", "HDU", 8, 8000),
]
IPD_CASES = [
    # (diagnosis, department code, avg stay days, discharge diagnosis, ward preference)
    ("Dengue fever with warning signs", "MED", 4, "Dengue fever, recovered", "General"),
    ("Community acquired pneumonia", "CHST", 6, "Pneumonia, resolved", "General"),
    ("Acute exacerbation of COPD", "CHST", 5, "COPD exacerbation, stabilised", "General"),
    ("Acute coronary syndrome (NSTEMI)", "CARD", 5, "NSTEMI, managed medically", "CCU"),
    ("Hypertensive urgency", "CARD", 3, "Hypertension, controlled", "General"),
    ("Diabetic ketoacidosis", "ENDO", 4, "DKA, resolved", "HDU"),
    ("Acute gastroenteritis with severe dehydration", "MED", 3, "AGE, rehydrated", "General"),
    ("Enteric fever", "MED", 6, "Enteric fever, afebrile", "General"),
    ("Normal vaginal delivery", "GYN", 2, "NVD, mother and baby well", "Maternity"),
    ("Lower segment caesarean section", "GYN", 4, "LSCS, uneventful recovery", "Maternity"),
    ("Symptomatic cholelithiasis for laparoscopic cholecystectomy", "SURG", 3, "Post laparoscopic cholecystectomy", "Cabin"),
    ("Acute appendicitis", "SURG", 3, "Post appendicectomy", "General"),
    ("Fracture neck of femur", "ORTH", 8, "Post DHS fixation", "Cabin"),
    ("Ischaemic stroke", "NEUR", 7, "Stroke, rehabilitation advised", "HDU"),
    ("Acute kidney injury", "NEPH", 6, "AKI, renal function improving", "General"),
    ("Severe pneumonia in child", "PED", 5, "Pneumonia, recovered", "Pediatric"),
    ("Neonatal jaundice", "PED", 3, "Neonatal jaundice, phototherapy completed", "Pediatric"),
    ("Septic shock", "MED", 9, "Sepsis, recovered", "ICU"),
]
DISCHARGE_CONDITIONS = ["Improved", "Improved", "Improved", "Cured", "Stable", "Referred", "DORB"]

ER_COMPLAINTS = [
    ("Road traffic accident with head injury", "red", 2), ("Chest pain with sweating", "red", 1), ("Severe breathlessness", "orange", 2),
    ("High fever with convulsion", "orange", 2), ("Abdominal pain with vomiting", "yellow", 3), ("Cut injury on hand", "green", 4),
    ("Fall from height", "orange", 2), ("Poisoning (organophosphorus)", "red", 1), ("Snake bite", "orange", 2),
    ("Burn injury (scald)", "yellow", 3), ("Loose motion with dehydration", "yellow", 3), ("Dog bite", "green", 4),
    ("Hypoglycaemia", "orange", 2), ("Unconsciousness", "red", 1), ("Allergic reaction with rash", "yellow", 3),
    ("Fever and body ache", "blue", 5), ("Asthma attack", "orange", 2), ("Bleeding per vagina in pregnancy", "red", 1),
]

OT_PROCEDURES = [
    ("Laparoscopic Cholecystectomy", "SURG", "elective", 90, 45000), ("Open Appendicectomy", "SURG", "emergency", 60, 30000),
    ("Mesh Hernioplasty", "SURG", "elective", 75, 35000), ("Lower Segment Caesarean Section", "GYN", "elective", 60, 40000),
    ("Total Abdominal Hysterectomy", "GYN", "elective", 120, 60000), ("Dynamic Hip Screw Fixation", "ORTH", "emergency", 120, 70000),
    ("Total Knee Replacement", "ORTH", "elective", 150, 250000), ("Phacoemulsification with IOL", "EYE", "minor", 30, 25000),
    ("Tonsillectomy", "ENT", "elective", 45, 25000), ("Septoplasty", "ENT", "elective", 60, 30000),
    ("PCNL (Kidney Stone)", "URO", "elective", 120, 80000), ("TURP", "URO", "elective", 90, 70000),
    ("Incision & Drainage of Abscess", "SURG", "minor", 20, 5000), ("Circumcision", "SURG", "minor", 20, 6000),
]

INVENTORY_ITEMS = [
    # (code, name, category, item_type, uom, unit_cost, reorder, store)
    ("INV-001", "Disposable Syringe 5 ml", "Medical Consumables", "consumable", "pcs", 6, 2000, "Central Store"),
    ("INV-002", "IV Cannula 22G", "Medical Consumables", "consumable", "pcs", 25, 500, "Central Store"),
    ("INV-003", "IV Infusion Set", "Medical Consumables", "consumable", "pcs", 22, 800, "Central Store"),
    ("INV-004", "Surgical Gloves 7.0 (sterile)", "Medical Consumables", "consumable", "pair", 35, 1000, "OT Store"),
    ("INV-005", "Examination Gloves (box of 100)", "Medical Consumables", "consumable", "box", 650, 50, "Central Store"),
    ("INV-006", "Face Mask 3-ply (box of 50)", "Medical Consumables", "consumable", "box", 180, 100, "Central Store"),
    ("INV-007", "Gauze Swab 10x10 cm", "Medical Consumables", "consumable", "pack", 40, 400, "Central Store"),
    ("INV-008", "Cotton Roll 500 g", "Medical Consumables", "consumable", "roll", 210, 60, "Central Store"),
    ("INV-009", "Urine Catheter (Foley 16F)", "Medical Consumables", "consumable", "pcs", 95, 200, "Ward Store"),
    ("INV-010", "Urine Bag 2000 ml", "Medical Consumables", "consumable", "pcs", 45, 300, "Ward Store"),
    ("INV-011", "Surgical Drape Set", "OT Consumables", "consumable", "set", 850, 40, "OT Store"),
    ("INV-012", "Vicryl 2-0 Suture", "OT Consumables", "consumable", "pcs", 420, 100, "OT Store"),
    ("INV-013", "Prolene Mesh 15x15 cm", "Implants", "implant", "pcs", 4500, 10, "OT Store"),
    ("INV-014", "DHS Plate & Screw Set", "Implants", "implant", "set", 18000, 4, "OT Store"),
    ("INV-015", "Foldable IOL (Acrylic)", "Implants", "implant", "pcs", 6500, 10, "OT Store"),
    ("INV-016", "ECG Electrode", "Medical Consumables", "consumable", "pcs", 12, 1000, "Central Store"),
    ("INV-017", "Oxygen Mask (Adult)", "Medical Consumables", "consumable", "pcs", 120, 100, "Ward Store"),
    ("INV-018", "Nebulizer Mask Kit", "Medical Consumables", "consumable", "pcs", 150, 80, "Emergency Store"),
    ("INV-019", "Blood Collection Tube (EDTA)", "Lab Consumables", "consumable", "pcs", 9, 3000, "Lab Store"),
    ("INV-020", "Blood Collection Tube (Plain)", "Lab Consumables", "consumable", "pcs", 8, 3000, "Lab Store"),
    ("INV-021", "Urine Container (sterile)", "Lab Consumables", "consumable", "pcs", 10, 1500, "Lab Store"),
    ("INV-022", "Blood Bag 450 ml (CPDA-1)", "Blood Bank Consumables", "consumable", "pcs", 320, 150, "Blood Bank Store"),
    ("INV-023", "Pulse Oximeter (fingertip)", "Equipment", "equipment", "pcs", 1800, 10, "Central Store"),
    ("INV-024", "Digital Thermometer", "Equipment", "equipment", "pcs", 250, 30, "Central Store"),
    ("INV-025", "BP Machine (Aneroid)", "Equipment", "equipment", "pcs", 2200, 8, "Central Store"),
    ("INV-026", "Hand Sanitizer 500 ml", "Housekeeping", "general", "bottle", 260, 100, "Central Store"),
    ("INV-027", "Hexisol Hand Rub 250 ml", "Housekeeping", "general", "bottle", 180, 120, "Central Store"),
    ("INV-028", "Bed Sheet (white)", "Linen", "general", "pcs", 450, 100, "Linen Store"),
    ("INV-029", "Patient Gown", "Linen", "general", "pcs", 380, 100, "Linen Store"),
    ("INV-030", "Bleaching Powder 1 kg", "Housekeeping", "general", "kg", 95, 50, "Central Store"),
    ("INV-031", "Miniket Rice", "Kitchen", "general", "kg", 72, 300, "Kitchen Store"),
    ("INV-032", "Masoor Dal", "Kitchen", "general", "kg", 110, 100, "Kitchen Store"),
    ("INV-033", "Soybean Oil", "Kitchen", "general", "litre", 170, 80, "Kitchen Store"),
    ("INV-034", "Broiler Chicken", "Kitchen", "general", "kg", 190, 60, "Kitchen Store"),
    ("INV-035", "Rui Fish", "Kitchen", "general", "kg", 320, 40, "Kitchen Store"),
    ("INV-036", "Egg", "Kitchen", "general", "pcs", 12, 600, "Kitchen Store"),
    ("INV-037", "Milk (pasteurised)", "Kitchen", "general", "litre", 90, 100, "Kitchen Store"),
    ("INV-038", "A4 Paper (ream)", "Stationery", "general", "ream", 420, 40, "Central Store"),
    ("INV-039", "Thermal Printer Roll", "Stationery", "general", "roll", 60, 200, "Central Store"),
    ("INV-040", "X-Ray Film 14x17", "Radiology Consumables", "consumable", "sheet", 180, 300, "Radiology Store"),
]
REAGENTS = [
    ("REG-001", "CBC Diluent (Sysmex)", "hematology", "Sysmex XN-550", 18000), ("REG-002", "Lyse Reagent (Sysmex)", "hematology", "Sysmex XN-550", 22000),
    ("REG-003", "Glucose Reagent (GOD-PAP)", "biochemistry", "Beckman AU480", 6500), ("REG-004", "Creatinine Reagent", "biochemistry", "Beckman AU480", 7800),
    ("REG-005", "ALT Reagent", "biochemistry", "Beckman AU480", 6900), ("REG-006", "Cholesterol Reagent", "biochemistry", "Beckman AU480", 7200),
    ("REG-007", "TSH Reagent Pack", "immunology", "Roche Cobas e411", 38000), ("REG-008", "Troponin I Kit", "immunology", "Roche Cobas e411", 52000),
    ("REG-009", "HbA1c Reagent", "biochemistry", "Bio-Rad D-10", 41000), ("REG-010", "Dengue NS1 Kit (ICT)", "immunology", "Manual", 12500),
]
SUPPLIERS = [
    ("Medilink Surgical Ltd", "Shamsul Alam", "Bangla Motor, Dhaka"), ("Popular Diagnostics Supplies", "Rezaul Karim", "Dhanmondi, Dhaka"),
    ("Sysmex Bangladesh (Distributor)", "Imtiaz Ahmed", "Banani, Dhaka"), ("Beckman Coulter Agent - Biomedica", "Faisal Haque", "Mohakhali, Dhaka"),
    ("Square Pharmaceuticals Depot", "Abdul Latif", "Tejgaon I/A, Dhaka"), ("Beximco Pharma Depot", "Nazmul Huda", "Tongi, Gazipur"),
    ("Incepta Pharmaceuticals Depot", "Jahid Hasan", "Savar, Dhaka"), ("Renata Limited Depot", "Mamun Rashid", "Mirpur, Dhaka"),
    ("Linen House BD", "Shahana Begum", "Old Dhaka"), ("Karwan Bazar Kitchen Supplies", "Mokbul Hossain", "Karwan Bazar, Dhaka"),
    ("Navana Medical Gas", "Salim Uddin", "Narayanganj"), ("Office Point Stationery", "Rakibul Islam", "Nilkhet, Dhaka"),
]
HR_DESIGNATIONS = [
    ("Medical Director", "G1"), ("Consultant", "G2"), ("Medical Officer", "G4"), ("Nursing Superintendent", "G3"), ("Senior Staff Nurse", "G5"),
    ("Staff Nurse", "G6"), ("Lab Technologist", "G6"), ("Radiographer", "G6"), ("Pharmacist", "G6"), ("Accountant", "G5"),
    ("Billing Officer", "G7"), ("Front Desk Executive", "G7"), ("HR Executive", "G5"), ("Store Keeper", "G7"), ("Ward Boy", "G9"),
    ("Aya", "G9"), ("Cleaner", "G10"), ("Security Guard", "G10"), ("Driver", "G8"), ("Cook", "G9"), ("IT Officer", "G5"), ("Manager (Admin)", "G3"),
]
EXPENSE_VENDORS = [
    ("Electricity", "DESCO", 5030, (380000, 520000)), ("Water", "Dhaka WASA", 5030, (35000, 60000)), ("Gas", "Titas Gas", 5030, (18000, 30000)),
    ("Internet", "Link3 Technologies", 5030, (25000, 25000)), ("Medical Oxygen", "Linde Bangladesh", 5180, (90000, 160000)),
    ("Generator Fuel", "Padma Oil (Meghna Filling Station)", 5180, (60000, 140000)), ("Maintenance", "Walton Service Center", 5040, (20000, 90000)),
    ("Lift Maintenance", "Otis Elevator BD", 5040, (30000, 30000)), ("Cleaning Service", "Clean Pro Services", 5180, (120000, 120000)),
    ("Security Service", "Elite Security Services", 5180, (180000, 180000)), ("Printing", "Ananda Printers", 5180, (8000, 25000)),
    ("Laundry", "Dhobi Ghar Laundry", 5180, (40000, 65000)), ("Waste Management", "PRISM Bangladesh", 5180, (22000, 22000)),
]
BLOOD_GROUPS = ["O+"] * 34 + ["B+"] * 30 + ["A+"] * 24 + ["AB+"] * 7 + ["O-"] * 2 + ["B-"] * 1 + ["A-"] * 1 + ["AB-"] * 1
INSURERS = ["Pragati Life Insurance", "MetLife Bangladesh", "Green Delta Insurance", "Delta Life Insurance", "Guardian Life Insurance"]
CORPORATES = ["Square Group", "Bashundhara Group", "BRAC Bank PLC", "Grameenphone Ltd", "Walton Hi-Tech", "PRAN-RFL Group", "Robi Axiata", "Dutch-Bangla Bank PLC"]
HOSPITALS_REFER = ["Dhaka Medical College Hospital", "BSMMU", "National Institute of Cardiovascular Diseases", "National Institute of Neurosciences", "Square Hospitals Ltd", "Evercare Hospital Dhaka", "United Hospital Ltd"]
DIET_TYPES = [
    ("REG", "Regular Diet", False, False, None), ("SOFT", "Soft Diet", False, False, "No spicy or fried food"),
    ("LIQ", "Liquid Diet", False, True, "Clear liquids only"), ("DIAB", "Diabetic Diet", False, False, "No sugar, controlled carbohydrate"),
    ("RENAL", "Renal Diet", False, True, "Low salt, low potassium, protein restricted"), ("CARD", "Cardiac Diet", False, False, "Low salt, low fat"),
    ("HP", "High Protein Diet", False, False, None), ("NPO", "Nothing by Mouth (NPO)", True, True, "Nil per oral"),
    ("PED", "Paediatric Diet", False, False, None), ("POSTOP", "Post-operative Diet", False, True, "Progress liquid to soft"),
]
MEALS = [("breakfast", "Breakfast", "07:30"), ("morning_snack", "Morning Snack", "10:30"), ("lunch", "Lunch", "13:00"),
         ("evening_snack", "Evening Snack", "17:00"), ("dinner", "Dinner", "20:00")]
MEAL_PLANS = [
    ("REG", "breakfast", "Ruti, vegetable bhaji and egg", "Atta ruti, mixed vegetables, boiled egg", 450),
    ("REG", "lunch", "Rice, dal, fish curry and vegetables", "Miniket rice, masoor dal, rui fish, seasonal vegetable", 650),
    ("REG", "dinner", "Rice, chicken curry and dal", "Rice, chicken, dal", 600),
    ("SOFT", "lunch", "Khichuri with egg", "Rice, moong dal, egg", 500), ("DIAB", "lunch", "Brown rice, fish and salad", "Brown rice, fish, cucumber", 520),
    ("LIQ", "breakfast", "Milk and juice", "Milk, fruit juice", 250), ("RENAL", "lunch", "Low salt rice and chicken", "Rice, chicken, bottle gourd", 500),
    ("CARD", "dinner", "Ruti and vegetable", "Ruti, vegetable curry", 380), ("PED", "lunch", "Soft khichuri", "Rice, dal, vegetables", 400),
]
