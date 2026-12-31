// Parallel English and Bangla copy. Rows contain the introduction, numbered steps and one final check.
const manual = {
  "roles": [
    {
      "code": "COMMON",
      "n": [
        "Start here",
        "শুরু করুন"
      ],
      "g": 0
    },
    {
      "code": "SUPER_ADMIN",
      "n": [
        "Super Admin",
        "সুপার অ্যাডমিন"
      ],
      "g": 1
    },
    {
      "code": "ADMIN",
      "n": [
        "Admin",
        "অ্যাডমিন"
      ],
      "g": 1
    },
    {
      "code": "INFORMATION_DESK",
      "n": [
        "Information Desk",
        "তথ্য ডেস্ক"
      ],
      "g": 2
    },
    {
      "code": "RECEPTIONIST",
      "n": [
        "Receptionist",
        "রিসেপশনিস্ট"
      ],
      "g": 2
    },
    {
      "code": "DOCTOR_ASSISTANT",
      "n": [
        "Doctor Assistant",
        "চিকিৎসকের সহকারী"
      ],
      "g": 2
    },
    {
      "code": "NURSE",
      "n": [
        "Nurse",
        "নার্স"
      ],
      "g": 3
    },
    {
      "code": "DOCTOR",
      "n": [
        "Doctor",
        "চিকিৎসক"
      ],
      "g": 3
    },
    {
      "code": "SAVEON_VISITING_DOCTOR",
      "n": [
        "Save On Visiting Doctor",
        "সেভ অন ভিজিটিং চিকিৎসক"
      ],
      "g": 3
    },
    {
      "code": "REFERRABLE_DOCTOR",
      "n": [
        "Referrable Doctor",
        "রেফারেল চিকিৎসক"
      ],
      "g": 3
    },
    {
      "code": "PATIENT",
      "n": [
        "Patient",
        "রোগী"
      ],
      "g": 4
    },
    {
      "code": "BILLING_STAFF",
      "n": [
        "Billing Staff",
        "বিলিং কর্মী"
      ],
      "g": 5
    },
    {
      "code": "LAB_TECHNICIAN",
      "n": [
        "Lab Technician",
        "ল্যাব টেকনিশিয়ান"
      ],
      "g": 6
    },
    {
      "code": "RADIOLOGY_TECHNICIAN",
      "n": [
        "Radiology Technician",
        "রেডিওলজি টেকনিশিয়ান"
      ],
      "g": 6
    },
    {
      "code": "REPORT_DELIVERY",
      "n": [
        "Report Delivery",
        "রিপোর্ট বিতরণ"
      ],
      "g": 6
    },
    {
      "code": "PHARMACIST",
      "n": [
        "Pharmacist",
        "ফার্মাসিস্ট"
      ],
      "g": 7
    },
    {
      "code": "INVENTORY_STAFF",
      "n": [
        "Inventory Staff",
        "স্টোর কর্মী"
      ],
      "g": 7
    },
    {
      "code": "INVENTORY_MANAGER",
      "n": [
        "Inventory Manager",
        "স্টোর ব্যবস্থাপক"
      ],
      "g": 7
    },
    {
      "code": "BLOOD_BANK_OFFICER",
      "n": [
        "Blood Bank Officer",
        "ব্লাড ব্যাংক কর্মকর্তা"
      ],
      "g": 7
    },
    {
      "code": "OT_MANAGER",
      "n": [
        "OT Manager",
        "অপারেশন থিয়েটার ব্যবস্থাপক"
      ],
      "g": 8
    },
    {
      "code": "SURGEON",
      "n": [
        "Surgeon",
        "সার্জন"
      ],
      "g": 8
    },
    {
      "code": "ANESTHETIST",
      "n": [
        "Anesthetist",
        "অ্যানেস্থেটিস্ট"
      ],
      "g": 8
    },
    {
      "code": "OT_NURSE",
      "n": [
        "OT Nurse",
        "ওটি নার্স"
      ],
      "g": 8
    },
    {
      "code": "OT_BILLING_OFFICER",
      "n": [
        "OT Billing Officer",
        "ওটি বিলিং কর্মকর্তা"
      ],
      "g": 8
    },
    {
      "code": "HR_MANAGER",
      "n": [
        "HR Manager",
        "মানবসম্পদ ব্যবস্থাপক"
      ],
      "g": 9
    },
    {
      "code": "DEPARTMENT_HEAD",
      "n": [
        "Department Head",
        "বিভাগীয় প্রধান"
      ],
      "g": 9
    },
    {
      "code": "EMPLOYEE",
      "n": [
        "Employee",
        "কর্মী"
      ],
      "g": 9
    },
    {
      "code": "PAYROLL_OFFICER",
      "n": [
        "Payroll Officer",
        "বেতন কর্মকর্তা"
      ],
      "g": 9
    },
    {
      "code": "ACCOUNTANT",
      "n": [
        "Accountant",
        "হিসাবরক্ষক"
      ],
      "g": 10
    },
    {
      "code": "MANAGEMENT",
      "n": [
        "Management",
        "ব্যবস্থাপনা কর্তৃপক্ষ"
      ],
      "g": 10
    },
    {
      "code": "DIETITIAN",
      "n": [
        "Dietitian",
        "পুষ্টিবিদ"
      ],
      "g": 11
    },
    {
      "code": "KITCHEN_STAFF",
      "n": [
        "Kitchen Staff",
        "রান্নাঘরের কর্মী"
      ],
      "g": 11
    },
    {
      "code": "CATERING_MANAGER",
      "n": [
        "Catering Manager",
        "খাদ্যসেবা ব্যবস্থাপক"
      ],
      "g": 11
    },
    {
      "code": "TRANSPORT_MANAGER",
      "n": [
        "Transport Manager",
        "পরিবহন ব্যবস্থাপক"
      ],
      "g": 11
    },
    {
      "code": "TRANSPORT_DRIVER",
      "n": [
        "Transport Driver",
        "গাড়িচালক"
      ],
      "g": 11
    }
  ],
  "groups": [
    [
      "Essentials",
      "প্রাথমিক নির্দেশনা"
    ],
    [
      "Administration",
      "প্রশাসন"
    ],
    [
      "Front desk",
      "ফ্রন্ট ডেস্ক"
    ],
    [
      "Clinical care",
      "চিকিৎসাসেবা"
    ],
    [
      "Patient portal",
      "রোগীর পোর্টাল"
    ],
    [
      "Billing",
      "বিলিং"
    ],
    [
      "Diagnostics",
      "রোগনির্ণয়"
    ],
    [
      "Pharmacy, stock and blood",
      "ফার্মেসি, স্টোর ও রক্ত"
    ],
    [
      "Operating theatre",
      "অপারেশন থিয়েটার"
    ],
    [
      "People and payroll",
      "কর্মী ও বেতন"
    ],
    [
      "Finance and reports",
      "হিসাব ও প্রতিবেদন"
    ],
    [
      "Meals and transport",
      "খাবার ও পরিবহন"
    ]
  ],
  "entries": [
    {
      "role": "COMMON",
      "screen": "guest-auth-login",
      "t": [
        "Sign in and find your workspace",
        "লগইন করে নিজের কাজ খুঁজুন"
      ],
      "path": "Sign In → Manual",
      "rows": [
        [
          "Use a named staff account or a linked patient account. The screens in this guide contain training data.",
          "নিজের স্টাফ অথবা রোগী অ্যাকাউন্ট ব্যবহার করুন। এই নির্দেশিকার ছবিগুলোতে প্রশিক্ষণের নমুনা তথ্য আছে।"
        ],
        [
          "Enter Username or Email and Password. Choose Sign In once. Staff get access from their administrator. Patients can use Create patient account.",
          "Username or Email ও Password লিখে একবার Sign In চাপুন। কর্মীরা অ্যাডমিনের কাছ থেকে অ্যাকাউন্ট নেবেন। রোগীরা Create patient account ব্যবহার করতে পারেন।"
        ],
        [
          "If Reset temporary password appears, enter a new private password and confirm it. Select Update Password before opening another page.",
          "Reset temporary password এলে নতুন ব্যক্তিগত পাসওয়ার্ড দুবার লিখুন। অন্য পেজ খোলার আগে Update Password চাপুন।"
        ],
        [
          "Check the account name and role in the top bar. A staff dashboard and My Portal serve different users. Use Manual to reopen these instructions.",
          "উপরের বারে নাম ও ভূমিকা মিলিয়ে নিন। কর্মীর ড্যাশবোর্ড ও রোগীর My Portal আলাদা। আবার নির্দেশিকা পড়তে Manual খুলুন।"
        ],
        [
          "Use the sidebar for modules and the top tabs for open pages. Save a draft before switching records. At shift end open the account menu and log out.",
          "বাঁ পাশে মডিউল ও উপরে খোলা পেজের ট্যাব পাবেন। রেকর্ড বদলানোর আগে খসড়া রাখুন। শিফট শেষে অ্যাকাউন্ট মেনু থেকে লগআউট করুন।"
        ],
        [
          "Wrong workspace or missing menu? Check the signed-in account, branch, role, assigned records and subscription with an administrator. Never borrow a login.",
          "ভুল পেজ বা মেনু নেই? অ্যাডমিনের সঙ্গে অ্যাকাউন্ট, শাখা, ভূমিকা, দায়িত্বপ্রাপ্ত রেকর্ড ও সাবস্ক্রিপশন যাচাই করুন। অন্যের লগইন ব্যবহার করবেন না।"
        ]
      ]
    },
    {
      "role": "COMMON",
      "screen": "super_admin-queue",
      "t": [
        "Follow a patient through the desks",
        "রোগীর সেবার ধাপগুলো অনুসরণ করুন"
      ],
      "path": "Patients → Appointments → Billing → OPD",
      "rows": [
        [
          "Keep four identifiers separate. The patient number (MRN) stays with the person. Appointment, visit and invoice numbers identify different events.",
          "চারটি নম্বর আলাদা রাখুন। রোগী নম্বর বা MRN একই ব্যক্তির জন্য স্থায়ী। অ্যাপয়েন্টমেন্ট, ভিজিট ও বিলের নম্বর আলাদা কাজের জন্য।"
        ],
        [
          "Reception searches by mobile and confirms a second identifier. Use the existing MRN, book an available slot or register a walk-in and retain the reference.",
          "রিসেপশনে মোবাইল দিয়ে খুঁজে দ্বিতীয় পরিচয় মিলিয়ে নিন। আগের MRN ব্যবহার করে স্লট বুক করুন বা সরাসরি আসা রোগীর ভিজিট খুলুন। রেফারেন্স রাখুন।"
        ],
        [
          "Billing finds the appointment, checks the fee and records payment. Reception records arrival. A visit can wait for payment, arrival or nursing separately.",
          "বিলিং অ্যাপয়েন্টমেন্ট খুঁজে ফি যাচাই করে টাকা গ্রহণ করবে। রিসেপশন আগমন নথিভুক্ত করবে। টাকা, আগমন বা নার্সিংয়ের জন্য ভিজিট আলাদাভাবে অপেক্ষায় থাকতে পারে।"
        ],
        [
          "Nursing records observations. The assigned physician calls the patient, opens the matching visit and finalizes the prescription. Keep its barcode for subsequent orders.",
          "নার্স পর্যবেক্ষণ লিখবেন। নির্ধারিত চিকিৎসক রোগীকে ডেকে সঠিক ভিজিটে প্রেসক্রিপশন চূড়ান্ত করবেন। পরবর্তী অর্ডারের জন্য বারকোড রাখুন।"
        ],
        [
          "Bill ordered tests or medicines once. The appropriate desk collects samples, records imaging or dispenses medicines. Report delivery checks verification and dues before release.",
          "নির্দেশিত টেস্ট বা ওষুধ একবারই বিলে নিন। সংশ্লিষ্ট ডেস্ক নমুনা নেবে, ইমেজিং নথিভুক্ত করবে বা ওষুধ দেবে। রিপোর্ট দেওয়ার আগে যাচাই ও বকেয়া দেখুন।"
        ],
        [
          "Use Queue Management to check the correct queue, date and counter. Search the source record before issuing another token or charging again.",
          "Queue Management-এ সঠিক কিউ, তারিখ ও কাউন্টার দেখুন। আরেকটি টোকেন বা বিল করার আগে মূল রেকর্ড খুঁজুন।"
        ]
      ]
    },
    {
      "role": "COMMON",
      "screen": "super_admin-notifications",
      "t": [
        "Find work and recover safely",
        "কাজ খুঁজুন ও সমস্যার সমাধান করুন"
      ],
      "path": "Notifications → Action required",
      "rows": [
        [
          "Check the affected record before repeating an action after a timeout. A successful save may already be on the server.",
          "সংযোগে সমস্যা হলে একই কাজ আবার করার আগে রেকর্ড দেখুন। সার্ভারে হয়তো আগেই সংরক্ষিত হয়েছে।"
        ],
        [
          "Open the bell and review Action required, Unread and the time. Follow the record link if permitted. Marking a notice read does not complete the underlying task.",
          "ঘণ্টা খুলে Action required, Unread ও সময় দেখুন। অনুমতি থাকলে সংশ্লিষ্ট রেকর্ড খুলুন। নোটিশ পড়লে মূল কাজ সম্পন্ন হয় না।"
        ],
        [
          "Use Ctrl+K for the command palette, Alt+B for scanning and Alt+/ for a filter. Tab moves forward and Shift+Tab moves back. Esc closes temporary panels.",
          "কমান্ড খুঁজতে Ctrl+K, স্ক্যান করতে Alt+B ও ফিল্টারে যেতে Alt+/ চাপুন। Tab সামনে ও Shift+Tab পেছনে যায়। Esc সাময়িক প্যানেল বন্ধ করে।"
        ],
        [
          "For a blank queue, clear filters and check date, status, doctor, branch and any prerequisite step. Refresh only after preserving unsaved work.",
          "ফাঁকা তালিকায় ফিল্টার মুছে তারিখ, অবস্থা, ডাক্তার, শাখা ও আগের ধাপ দেখুন। অসম্পূর্ণ কাজ সংরক্ষণ করে Refresh করুন।"
        ],
        [
          "For an uncertain payment, find the invoice and review receipts. For an uncertain order, reopen its history. Send the desk lead the time, screen and reference through an approved channel.",
          "পেমেন্ট নিয়ে সন্দেহ হলে বিলের রসিদ দেখুন। অর্ডারের ইতিহাস আবার খুলুন। অনুমোদিত মাধ্যমে ডেস্ক প্রধানকে সময়, স্ক্রিন ও রেফারেন্স জানান।"
        ],
        [
          "Only share the minimum details needed. Remove patient identifiers from support screenshots. Never include passwords, verification codes or payment credentials.",
          "যতটুকু দরকার ততটুকুই জানান। সহায়তার ছবিতে রোগীর পরিচয় ঢেকে দিন। পাসওয়ার্ড, যাচাইকরণ কোড বা পেমেন্টের গোপন তথ্য দেবেন না।"
        ]
      ]
    },
    {
      "role": "SUPER_ADMIN",
      "screen": "super_admin-admin-roles",
      "t": [
        "Set role permissions",
        "ভূমিকা ও অনুমতি নির্ধারণ"
      ],
      "path": "Administration → Roles",
      "rows": [
        [
          "Plan what a staff member may view, create, approve and print. Saving a role affects everyone who holds it.",
          "কর্মী কী দেখতে, তৈরি, অনুমোদন ও প্রিন্ট করতে পারবেন ঠিক করুন। ভূমিকা বদলালে সেই ভূমিকার সবাই প্রভাবিত হন।"
        ],
        [
          "Check Hospital subscription first. A license controls available modules. Role permissions and branch or assignment scope narrow access within them.",
          "আগে Hospital subscription দেখুন। লাইসেন্স মডিউল নির্ধারণ করে। ভূমিকা ও শাখা বা দায়িত্বের সীমা সেই মডিউলে প্রবেশাধিকার ঠিক করে।"
        ],
        [
          "Choose Role to edit. Use Add Role only for a distinct job. Review how many people use an existing role before editing it.",
          "Role to edit থেকে ভূমিকা নিন। আলাদা কাজ হলেই Add Role ব্যবহার করুন। পুরোনো ভূমিকা সম্পাদনার আগে কতজন ব্যবহার করেন দেখুন।"
        ],
        [
          "Use Find permissions by module. Select the required view permissions and specific actions. Keep refunds, payroll approval, role management and posting separate where required.",
          "Find permissions-এ মডিউল খুঁজুন। দেখার অনুমতি ও প্রয়োজনীয় কাজ বাছুন। প্রয়োজন অনুযায়ী ফেরত, বেতন অনুমোদন, ভূমিকা ও হিসাব পোস্ট আলাদা রাখুন।"
        ],
        [
          "Choose Save Permissions. Reopen the role and compare the selections. In Users, inspect Effective Access and verify with an authorized test account after signing in again.",
          "Save Permissions চাপুন। আবার খুলে নির্বাচন মিলিয়ে নিন। Users-এ Effective Access দেখে অনুমোদিত পরীক্ষামূলক অ্যাকাউন্ট দিয়ে আবার লগইন করে যাচাই করুন।"
        ],
        [
          "A role with no assignments, including Demo unassigned role, has no operational workflow. Review direct permissions before adding broader access.",
          "Demo unassigned role-সহ কাজবিহীন ভূমিকায় অপারেশন চালানো যায় না। বাড়তি অধিকার দেওয়ার আগে সরাসরি অনুমতিগুলো দেখুন।"
        ]
      ]
    },
    {
      "role": "SUPER_ADMIN",
      "screen": "super_admin-configuration",
      "t": [
        "Review hospital configuration",
        "হাসপাতালের কনফিগারেশন যাচাই"
      ],
      "path": "Administration → Configuration",
      "rows": [
        [
          "A profile change may affect multiple departments. Identify the target branch and profile before making a change.",
          "একটি প্রোফাইল পরিবর্তনে একাধিক বিভাগ প্রভাবিত হতে পারে। আগে সঠিক শাখা ও প্রোফাইল ঠিক করুন।"
        ],
        [
          "Open Hospital Setup. Use Refresh and choose the relevant tab, such as Invoice Builder or Patient Portal. Record the current profile name and version.",
          "Hospital Setup খুলে Refresh করুন। Invoice Builder বা Patient Portal-এর মতো প্রয়োজনীয় ট্যাব বাছুন। বর্তমান প্রোফাইলের নাম ও সংস্করণ লিখে রাখুন।"
        ],
        [
          "Open the saved profile for the intended scope. Review the fields and any default selection. Change only approved settings and save a new version when offered.",
          "নির্ধারিত পরিসরের সংরক্ষিত প্রোফাইল খুলুন। ফিল্ড ও ডিফল্ট নির্বাচন দেখুন। শুধু অনুমোদিত সেটিং বদলান এবং সুযোগ থাকলে নতুন সংস্করণ রাখুন।"
        ],
        [
          "Reopen the affected page with a test record. Check Bangla text, invoice totals, patient access and print preview as appropriate before staff start using it.",
          "পরীক্ষার রেকর্ড দিয়ে সংশ্লিষ্ট পেজ আবার খুলুন। ব্যবহারের আগে প্রযোজ্য বাংলা লেখা, বিলের হিসাব, রোগীর প্রবেশাধিকার ও প্রিন্ট প্রিভিউ দেখুন।"
        ],
        [
          "For a module request, check license entitlement and dependencies. Record the reason and route any required approval to a different authorized person.",
          "মডিউল চালুর অনুরোধে লাইসেন্স ও নির্ভরশীল মডিউল দেখুন। কারণ লিখে প্রয়োজনীয় অনুমোদন অন্য অনুমোদিত ব্যক্তির কাছে পাঠান।"
        ],
        [
          "Development status on a training screen does not establish production access. An unavailable module needs a license or configuration review.",
          "প্রশিক্ষণের Development অবস্থা দিয়ে আসল লাইসেন্স বোঝা যায় না। মডিউল না পেলে লাইসেন্স বা কনফিগারেশন যাচাই করুন।"
        ]
      ]
    },
    {
      "role": "SUPER_ADMIN",
      "screen": "super_admin-scanner-settings",
      "t": [
        "Set up barcodes and verify printing",
        "বারকোড সেটআপ ও প্রিন্ট পরীক্ষা"
      ],
      "path": "Administration → Barcode & QR Settings",
      "rows": [
        [
          "Use the correct scope for the label, card or document. One test print can catch the wrong printer scale before a batch is issued.",
          "লেবেল, কার্ড বা নথি অনুযায়ী পরিসর বাছুন। একবার পরীক্ষামূলক প্রিন্টে পুরো ব্যাচের আগে স্কেলের ভুল ধরা যায়।"
        ],
        [
          "Review Global defaults, Patient cards, Clinical labels and Document verification. Choose the scope used at the desk and confirm the barcode format with the scanner operator.",
          "Global defaults, Patient cards, Clinical labels ও Document verification দেখুন। ডেস্কের পরিসর বেছে স্ক্যানারের সঙ্গে ফরম্যাট মিলিয়ে নিন।"
        ],
        [
          "For patient cards open Patient ID Card Template. Set card size, logo, header, footer and the minimum visible fields. Use Save Template after review.",
          "রোগীর কার্ডের জন্য Patient ID Card Template খুলুন। আকার, লোগো, হেডার, ফুটার ও ন্যূনতম তথ্য বেছে দেখে Save Template চাপুন।"
        ],
        [
          "Print a sample at actual size. Scan with Alt+B and compare the full identifier, including leading zeros, with the source record. Test reprinting without issuing a new identity.",
          "আসল মাপে নমুনা প্রিন্ট করুন। Alt+B দিয়ে স্ক্যান করে শুরুর শূন্যসহ পুরো নম্বর মূল রেকর্ডে মিলিয়ে নিন। নতুন পরিচয় না খুলে পুনর্মুদ্রণ পরীক্ষা করুন।"
        ],
        [
          "If a scan opens another record, stop using that batch. Check stock size, margins, barcode type and the linked identifier before resuming.",
          "স্ক্যানে অন্য রেকর্ড এলে ব্যাচটি ব্যবহার বন্ধ করুন। আবার শুরুর আগে কাগজ, মার্জিন, বারকোডের ধরন ও সংযুক্ত নম্বর যাচাই করুন।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "admin-admin-users",
      "t": [
        "Create and review a staff account",
        "কর্মীর অ্যাকাউন্ট তৈরি ও যাচাই"
      ],
      "path": "Administration → Users",
      "rows": [
        [
          "Use one account per person. A directory listing alone does not make a doctor selectable in OPD.",
          "প্রত্যেকের নিজস্ব অ্যাকাউন্ট রাখুন। শুধু ডিরেক্টরিতে নাম থাকলে OPD-তে চিকিৎসক বাছা যায় না।"
        ],
        [
          "Search the directory by name, username or email. Inspect any matching profile, role, department and active status before using Add User.",
          "নাম, ইউজারনেম বা ইমেইলে ডিরেক্টরি খুঁজুন। Add User চাপার আগে মিল পাওয়া প্রোফাইল, ভূমিকা, বিভাগ ও সক্রিয়তা দেখুন।"
        ],
        [
          "Enter the approved staff identity, unique login, branch and department. Link the correct employee when the HR selector is available. Patient links require identity verification.",
          "অনুমোদিত পরিচয়, স্বতন্ত্র লগইন, শাখা ও বিভাগ দিন। HR তালিকা থাকলে সঠিক কর্মী যুক্ত করুন। রোগীর লিংকের আগে পরিচয় যাচাই করুন।"
        ],
        [
          "Assign the least access needed. For a clinician check the doctor and referral flags separately. Save once, search again and open Effective Access.",
          "প্রয়োজনমতো সীমিত অধিকার দিন। চিকিৎসক ও রেফারেলের চিহ্ন আলাদা করে দেখুন। একবার সংরক্ষণ করে আবার খুঁজে Effective Access খুলুন।"
        ],
        [
          "Hand over temporary credentials privately. Ask the user to change them at first sign-in. Check their menus and one permitted action without sharing your own account.",
          "নিরাপদে অস্থায়ী লগইন দিন। প্রথমবার পাসওয়ার্ড বদলাতে বলুন। নিজের লগইন না দিয়ে ব্যবহারকারীর মেনু ও অনুমোদিত একটি কাজ যাচাই করুন।"
        ],
        [
          "If HR is unavailable, check subscription and staff permissions. Avoid creating a second account to resolve a missing employee link.",
          "HR না এলে লাইসেন্স ও কর্মীর অনুমতি দেখুন। কর্মীর লিংক না পাওয়ায় আরেকটি অ্যাকাউন্ট খুলবেন না।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "admin-patients-id-card-settings",
      "t": [
        "Set up patient ID cards",
        "রোগীর আইডি কার্ড সেটআপ"
      ],
      "path": "Patients → Patient ID Card Template",
      "rows": [
        [
          "Choose the correct card stock and the minimum approved patient details.",
          "সঠিক কার্ডের কাগজ ও অনুমোদিত প্রয়োজনীয় তথ্য বাছুন।"
        ],
        [
          "Review the current preview. Set Card size, approved Logo URL, Header, Footer and Theme color.",
          "আগের প্রিভিউ দেখুন। Card size, অনুমোদিত Logo URL, Header, Footer ও Theme color বাছুন।"
        ],
        [
          "Choose the barcode type and Standard card or Compact layout. Review the phone, emergency contact, age and issue date switches.",
          "বারকোডের ধরন ও Standard card বা Compact বাছুন। ফোন, জরুরি যোগাযোগ, বয়স ও ইস্যুর তারিখ দেখানোর অপশন দেখুন।"
        ],
        [
          "Use Save Template. Check the sample in preview, then print and scan a training card before issuing live cards.",
          "Save Template চাপুন। প্রিভিউতে নমুনা দেখে আসল কার্ড দেওয়ার আগে প্রশিক্ষণের কার্ড প্রিন্ট ও স্ক্যান করুন।"
        ],
        [
          "If a code is unreadable, check the card size, scaling and reader format. Confirm the scanned patient number before handing over a card.",
          "কোড পড়া না গেলে কার্ডের মাপ, স্কেল ও স্ক্যানারের ধরন দেখুন। কার্ড দেওয়ার আগে স্ক্যান করা রোগী নম্বর মেলান।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "admin-ipd-settings",
      "t": [
        "Configure beds and ward rules",
        "বেড ও ওয়ার্ডের নিয়ম নির্ধারণ"
      ],
      "path": "IPD → Settings → Beds",
      "rows": [
        [
          "The admission screen uses the managed bed list and daily charges configured here.",
          "এখানকার বেড তালিকা ও দৈনিক চার্জ ভর্তি ফর্মে ব্যবহৃত হয়।"
        ],
        [
          "Review existing wards and bed numbers. Check bed types, availability, cleaning and maintenance statuses before using Add Bed.",
          "আগের ওয়ার্ড ও বেড নম্বর দেখুন। Add Bed-এর আগে বেডের ধরন, প্রাপ্যতা, পরিচ্ছন্নতা ও রক্ষণাবেক্ষণ অবস্থা মেলান।"
        ],
        [
          "Set the approved ward, bed identifier, type and charge. Check the bed list after saving and confirm availability with the ward.",
          "অনুমোদিত ওয়ার্ড, বেড নম্বর, ধরন ও চার্জ দিন। সংরক্ষণের পর তালিকা দেখে ওয়ার্ডে প্রাপ্যতা নিশ্চিত করুন।"
        ],
        [
          "Review Admission, Staff Rules, Handover, Clinical Docs and Discharge separately. Back up approved rules before Save IPD Settings.",
          "Admission, Staff Rules, Handover, Clinical Docs ও Discharge আলাদা দেখুন। Save IPD Settings-এর আগে অনুমোদিত নিয়মের কপি রাখুন।"
        ],
        [
          "Leave advanced JSON fields unchanged unless an authorized configuration has been validated. Test admission and clearance on a training case.",
          "অনুমোদিত সেটিং যাচাই না হলে উন্নত JSON অপরিবর্তিত রাখুন। নমুনা কেসে ভর্তি ও ছাড়পত্র পরীক্ষা করুন।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "detail-super_admin-opd-settings",
      "t": [
        "Set doctor fees, headers and slots",
        "চিকিৎসকের ফি, হেডার ও স্লট"
      ],
      "path": "OPD → Doctor Settings → Configure",
      "rows": [
        [
          "Work through the three settings for one doctor at a time. Choose the doctor again whenever you switch settings.",
          "একবারে একজনের তিনটি সেটিং সম্পন্ন করুন। সেটিং বদলালে ডাক্তার আবার মিলিয়ে নিন।"
        ],
        [
          "Open Fee Related Settings and choose Configure. Select Doctor. Enter the confirmed Consultation Fee, Follow-up Fee and Follow-up Days, then Save OPD Settings.",
          "Fee Related Settings থেকে Configure চাপুন। Doctor বেছে নিশ্চিত Consultation Fee, Follow-up Fee ও Follow-up Days দিন। Save OPD Settings চাপুন।"
        ],
        [
          "Open Prescription Header Settings. Verify name, qualifications, specialty, workplace, room and contact information. Preview a sample before issuing prescriptions.",
          "Prescription Header Settings খুলুন। নাম, ডিগ্রি, বিশেষত্ব, কর্মস্থল, কক্ষ ও যোগাযোগ মিলিয়ে নমুনা প্রিভিউ দেখুন।"
        ],
        [
          "In Doctor Slot Schedule choose the approved weekday, start and end, slot duration and buffer. Check for overlap and save. Verify the local time in New Appointment.",
          "Doctor Slot Schedule-এ অনুমোদিত বার, শুরু, শেষ, স্লটের দৈর্ঘ্য ও বিরতি দিন। সময়ের সংঘাত দেখে সংরক্ষণ করুন। New Appointment-এ স্থানীয় সময় যাচাই করুন।"
        ],
        [
          "A zero fee may mean no price was supplied. A directory notice is not a bookable schedule. Confirm both with the hospital before booking.",
          "শূন্য ফি মানে মূল্য পাওয়া যায়নি এমনও হতে পারে। ডিরেক্টরির সময়সূচি থেকে নিজে থেকেই স্লট তৈরি হয় না। বুকিংয়ের আগে দুটোই নিশ্চিত করুন।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "form-super_admin-diagnostics-settings",
      "t": [
        "Maintain the diagnostic catalog",
        "টেস্ট ও মূল্যতালিকা পরিচালনা"
      ],
      "path": "Diagnostics → Settings",
      "rows": [
        [
          "Search before adding a test. Keep laboratory and imaging codes distinct even when names look similar.",
          "টেস্ট যোগ করার আগে খুঁজুন। নাম কাছাকাছি হলেও ল্যাব ও ইমেজিং কোড আলাদা রাখুন।"
        ],
        [
          "Filter by service area and status. Include Inactive and search by code or test name. Match the exact view, panel or specimen to the confirmed price list.",
          "সেবার ধরন ও অবস্থা দিয়ে খুঁজুন। Inactive-ও দেখে কোড বা নাম মিলান। নিশ্চিত মূল্যতালিকার সঙ্গে ভিউ, প্যানেল বা নমুনা মিলিয়ে নিন।"
        ],
        [
          "Edit the matching entry or use Add Setting. Check category, code, name, fee and room. Use approved specimen, unit, reporting template and turnaround details only.",
          "মিল পাওয়া রেকর্ড সম্পাদনা করুন অথবা Add Setting চাপুন। বিভাগ, কোড, নাম, ফি ও কক্ষ দেখুন। অনুমোদিত নমুনা, একক, রিপোর্ট টেমপ্লেট ও সময় দিন।"
        ],
        [
          "Keep uncertain prices Inactive. After approval select Active and Save Setting. Find the same code in the billing item search and compare the rate before posting anything.",
          "অনিশ্চিত দাম Inactive রাখুন। অনুমোদন পেলে Active করে Save Setting চাপুন। বিল পোস্টের আগে একই কোড খুঁজে দাম যাচাই করুন।"
        ],
        [
          "If an older service has a different price, ask the billing lead to resolve the conflict. A blank price must not become a free service by accident.",
          "পুরোনো সেবার দাম ভিন্ন হলে বিলিং প্রধানের কাছে যাচাই করুন। ফাঁকা দাম যেন ভুলে বিনামূল্যের সেবা না হয়।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "admin-billing-settings",
      "t": [
        "Review financial rules and settlements",
        "বিলের নিয়ম ও পাওনা যাচাই"
      ],
      "path": "Billing → Settings",
      "rows": [
        [
          "Use the correct effective period. Previously finalized invoices retain their saved rules.",
          "সঠিক কার্যকর সময় বাছুন। আগে চূড়ান্ত হওয়া বিলে তখনকার নিয়ম থাকে।"
        ],
        [
          "Choose the hospital, department, category, doctor, referrer or item scope. Check the selector and effective dates. A more specific rule can take priority.",
          "হাসপাতাল, বিভাগ, শ্রেণি, চিকিৎসক, রেফারার বা আইটেমের পরিসর বাছুন। নির্বাচিত মান ও তারিখ দেখুন। নির্দিষ্ট নিয়ম অগ্রাধিকার পেতে পারে।"
        ],
        [
          "Review allowed discounts, required approvals and display settings. Save the approved version. Use a sample quote to compare gross amount, discounts and net before rollout.",
          "অনুমোদিত ছাড়, প্রয়োজনীয় অনুমতি ও প্রদর্শনের সেটিং দেখুন। অনুমোদিত সংস্করণ রেখে নমুনা হিসাবে মোট দাম, ছাড় ও নেট মিলান।"
        ],
        [
          "Refresh the ledger. Check the participant, component, amount and state against the source invoice. Keep approval and payment separate. Record a settlement reason and amount only after authorization.",
          "লেজার রিফ্রেশ করুন। মূল বিলে প্রাপক, খাত, টাকা ও অবস্থা মিলান। অনুমোদন ও অর্থ দেওয়া আলাদা রাখুন। অনুমতি পেলে পরিমাণ ও কারণ লিখে নিষ্পত্তি করুন।"
        ],
        [
          "If a historical amount differs, inspect its saved version, credits and reversals first. Do not change a current rate to correct one old bill.",
          "পুরোনো অঙ্ক আলাদা হলে সংরক্ষিত সংস্করণ, ক্রেডিট ও বিপরীত এন্ট্রি দেখুন। একটি পুরোনো বিলের জন্য বর্তমান দাম পাল্টাবেন না।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "form-admin-diagnostics-orders",
      "t": [
        "Place an investigation order",
        "পরীক্ষার অর্ডার দিন"
      ],
      "path": "Diagnostics → Orders → New Order",
      "rows": [
        [
          "Check whether a prescription has already created the order before entering another.",
          "নতুন অর্ডারের আগে প্রেসক্রিপশন থেকে অর্ডার তৈরি হয়েছে কি না দেখুন।"
        ],
        [
          "Open Orders, search by patient or order and check the date and status filters.",
          "Orders খুলে রোগী বা অর্ডার খুঁজুন। তারিখ ও স্ট্যাটাস ফিল্টার দেখুন।"
        ],
        [
          "Choose New Order. Find the patient by mobile or ID and verify the selected record and service area.",
          "New Order চাপুন। মোবাইল বা আইডি দিয়ে রোগী খুঁজে নির্বাচিত রেকর্ড ও সেবার স্থান মিলিয়ে নিন।"
        ],
        [
          "Select the category and prescribed tests. Check each name and price, then use Save Investigation Order once.",
          "বিভাগ ও নির্ধারিত পরীক্ষাগুলো বাছুন। প্রতিটির নাম ও মূল্য দেখে একবার Save Investigation Order চাপুন।"
        ],
        [
          "Open the saved order and send the patient to billing with the order reference. Check payment before sample collection.",
          "সংরক্ষিত অর্ডারের নম্বরসহ রোগীকে বিলিংয়ে পাঠান। নমুনা নেওয়ার আগে পেমেন্ট দেখুন।"
        ],
        [
          "If the order exists but the charge is missing, ask billing to look it up before adding a separate charge.",
          "অর্ডার থাকলেও বিল দেখা না গেলে নতুন চার্জ যোগ করার আগে বিলিং কর্মীকে অর্ডারটি খুঁজতে বলুন।"
        ]
      ]
    },
    {
      "role": "ADMIN",
      "screen": "admin-telemedicine-waiting-room",
      "t": [
        "Coordinate an online visit",
        "অনলাইন ভিজিট সমন্বয় করুন"
      ],
      "path": "Telemedicine → Waiting Room",
      "rows": [
        [
          "Use this module when your branch has online appointments enabled.",
          "শাখায় অনলাইন অ্যাপয়েন্টমেন্ট চালু থাকলে এই মডিউল ব্যবহার করুন।"
        ],
        [
          "Check the assigned provider, date and available hours in Settings. Look for an existing appointment first.",
          "Settings থেকে নির্ধারিত চিকিৎসক, তারিখ ও সময় দেখুন। আগে থেকে বুকিং আছে কি না খুঁজুন।"
        ],
        [
          "Open New Online Appointment. Match the patient, choose a provider and time, then check the saved booking in Appointments.",
          "New Online Appointment খুলুন। রোগী, চিকিৎসক ও সময় বেছে সংরক্ষিত বুকিং Appointments-এ দেখুন।"
        ],
        [
          "Check Payments and Waiting Room. Verify the patient privately before the assigned clinician begins the consultation.",
          "Payments ও Waiting Room দেখুন। নির্ধারিত চিকিৎসক সেশন শুরুর আগে গোপনে রোগীর পরিচয় যাচাই করুন।"
        ],
        [
          "Review Completed and Reports for follow-up. Keep meeting details within the authorized care team and patient.",
          "ফলোআপের জন্য Completed ও Reports দেখুন। সেশনের তথ্য শুধু সংশ্লিষ্ট দল ও রোগীকে দিন।"
        ],
        [
          "For a missing session check the date, provider, payment and appointment status before rebooking.",
          "সেশন পাওয়া না গেলে পুনরায় বুকিংয়ের আগে তারিখ, চিকিৎসক, পেমেন্ট ও বুকিংয়ের অবস্থা মিলিয়ে নিন।"
        ]
      ]
    },
    {
      "role": "INFORMATION_DESK",
      "screen": "information_desk-information-desk",
      "t": [
        "Answer a visitor’s enquiry",
        "দর্শনার্থীকে সঠিক তথ্য দিন"
      ],
      "path": "Information Desk",
      "rows": [
        [
          "Use the directory to explain services, fees and visiting hours.",
          "সেবা, ফি ও চিকিৎসকের সময় জানাতে ডিরেক্টরি ব্যবহার করুন।"
        ],
        [
          "Ask which service or specialist the visitor needs. Search the directory and check the branch.",
          "কোন সেবা বা বিশেষজ্ঞ প্রয়োজন জানুন। ডিরেক্টরিতে খুঁজে শাখা মিলিয়ে নিন।"
        ],
        [
          "Read the matching doctor’s full name, department, visiting days and published fee. Check the date before quoting a schedule.",
          "চিকিৎসকের পুরো নাম, বিভাগ, বসার দিন ও নির্ধারিত ফি দেখুন। সময় জানানোর আগে তারিখ মিলিয়ে নিন।"
        ],
        [
          "Use Print information if a written copy is requested. Give the visitor the desk location and public contact details.",
          "লিখিত কপি চাইলে Print information চাপুন। ডেস্কের অবস্থান ও প্রকাশিত যোগাযোগ নম্বর দিন।"
        ],
        [
          "Directory hours do not reserve a slot. Refer the visitor to reception for a confirmed booking.",
          "ডিরেক্টরির সময় দেখলে স্লট বুক হয় না। বুকিং নিশ্চিত করতে রিসেপশনে পাঠান।"
        ]
      ]
    },
    {
      "role": "RECEPTIONIST",
      "screen": "receptionist-patients",
      "t": [
        "Find a patient and issue an ID card",
        "রোগী খুঁজুন ও আইডি কার্ড দিন"
      ],
      "path": "Patients → Patient List",
      "rows": [
        [
          "A family can share one phone. Use the patient number to distinguish records.",
          "পরিবারের একাধিক সদস্য একই ফোন ব্যবহার করতে পারেন। রোগী নম্বর দিয়ে রেকর্ড আলাদা করুন।"
        ],
        [
          "Search by mobile, patient ID or name. Clear filters if the expected record is missing.",
          "মোবাইল, রোগী আইডি বা নাম দিয়ে খুঁজুন। রেকর্ড না পেলে ফিল্টার সরান।"
        ],
        [
          "Verify the full name and a second identifier, such as date of birth or patient number. Open the matching record.",
          "পুরো নাম এবং জন্মতারিখ বা রোগী নম্বরের মতো আরেকটি তথ্য মেলান। সঠিক রেকর্ড খুলুন।"
        ],
        [
          "Review contact details. Use the ID card action where available, check the preview and give the printout to the verified patient.",
          "যোগাযোগের তথ্য দেখুন। অনুমতি থাকলে ID card খুলে প্রিভিউ দেখে সঠিক রোগীকে প্রিন্ট দিন।"
        ],
        [
          "If two records appear to belong to one person, note both IDs for an administrator. Avoid creating a third record.",
          "একই ব্যক্তির দুটি রেকর্ড থাকলে দুটি আইডিই অ্যাডমিনকে জানান। আরেকটি রেকর্ড খুলবেন না।"
        ]
      ]
    },
    {
      "role": "RECEPTIONIST",
      "screen": "receptionist-patients-new",
      "t": [
        "Register a new patient",
        "নতুন রোগী নিবন্ধন"
      ],
      "path": "Patients → New Patient",
      "rows": [
        [
          "Create a record only after checking the existing matches.",
          "আগের রেকর্ড যাচাই করে তবেই নতুন রোগী নিবন্ধন করুন।"
        ],
        [
          "Enter the mobile number and review the family members found. Select an existing patient if the details match.",
          "মোবাইল দিয়ে পরিবারের সদস্যদের তালিকা দেখুন। তথ্য মিলে গেলে আগের রোগীটি বাছুন।"
        ],
        [
          "For a new person enter their full name, gender and date of birth or age. Check whether the age unit is years, months or days.",
          "নতুন ব্যক্তির পুরো নাম, লিঙ্গ ও জন্মতারিখ বা বয়স লিখুন। বয়সের একক বছর, মাস না দিন তা মিলিয়ে নিন।"
        ],
        [
          "Complete the required contact and address fields. Add the emergency contact when provided and read back the phone number.",
          "আবশ্যিক যোগাযোগ ও ঠিকানা লিখুন। জরুরি যোগাযোগ দেওয়া হলে যোগ করুন। ফোন নম্বর পড়ে নিশ্চিত করুন।"
        ],
        [
          "Select Create Patient once. Copy the assigned patient ID into the booking or walk-in search.",
          "একবার Create Patient চাপুন। প্রাপ্ত রোগী আইডি দিয়ে বুকিং বা সরাসরি ভিজিটে রোগী খুঁজুন।"
        ],
        [
          "If saving times out, search the mobile number again before retrying.",
          "সংরক্ষণে সময় শেষ হলে আবার চেষ্টা করার আগে মোবাইল দিয়ে খুঁজুন।"
        ]
      ]
    },
    {
      "role": "RECEPTIONIST",
      "screen": "receptionist-appointments-create",
      "t": [
        "Book a consultation",
        "চিকিৎসকের সময় বুক করুন"
      ],
      "path": "Appointments → Create Appointment",
      "rows": [
        [
          "Use the live roster for a new visit or a follow-up.",
          "নতুন ভিজিট বা ফলোআপের জন্য বর্তমান রোস্টার ব্যবহার করুন।"
        ],
        [
          "Find the patient by mobile and select the right family member. Check the appointment type and department.",
          "মোবাইল দিয়ে সঠিক সদস্য বাছুন। অ্যাপয়েন্টমেন্টের ধরন ও বিভাগ যাচাই করুন।"
        ],
        [
          "Choose an available date. Compare the Doctor Roster with the requested clinician and choose an open time in Available Slots.",
          "খালি তারিখ বাছুন। Doctor Roster থেকে পছন্দের চিকিৎসক মিলিয়ে Available Slots থেকে সময় নিন।"
        ],
        [
          "Record the reason and any relevant front desk note. Read back the doctor, date, fee and time before Confirm Booking.",
          "কারণ ও প্রয়োজনীয় নোট লিখুন। Confirm Booking চাপার আগে চিকিৎসক, তারিখ, ফি ও সময় জানিয়ে নিশ্চিত করুন।"
        ],
        [
          "Find the saved appointment, share the reference and direct the patient to payment or check-in as indicated.",
          "বুকিং তালিকায় রেকর্ডটি দেখে নম্বর দিন। নির্দেশনা অনুযায়ী পেমেন্ট বা চেক-ইনে পাঠান।"
        ],
        [
          "If a slot fills while you are booking, refresh the roster and agree on a new time with the patient.",
          "বুকিং চলাকালে স্লট পূর্ণ হলে রোস্টার রিফ্রেশ করে রোগীর সম্মতিতে নতুন সময় নিন।"
        ]
      ]
    },
    {
      "role": "DOCTOR_ASSISTANT",
      "screen": "doctor_assistant-appointments",
      "t": [
        "Check arrivals and appointment status",
        "রোগীর আগমন ও বুকিং যাচাই"
      ],
      "path": "Appointments → Appointment List",
      "rows": [
        [
          "Use this list before sending a patient to the consultation queue.",
          "রোগীকে চিকিৎসকের কিউতে পাঠানোর আগে এই তালিকা দেখুন।"
        ],
        [
          "Filter by date and doctor. Find the booking by reference or patient and verify identity.",
          "তারিখ ও চিকিৎসক বাছুন। বুকিং নম্বর বা রোগী দিয়ে খুঁজে পরিচয় মেলান।"
        ],
        [
          "Review Scheduled, Confirmed and Checked In. Confirm or check in only if the action is available and the patient meets the desk requirements.",
          "Scheduled, Confirmed ও Checked In দেখুন। অনুমতি ও ডেস্কের শর্ত পূরণ হলে বুকিং নিশ্চিত বা চেক-ইন করুন।"
        ],
        [
          "Verify the payment state with billing and locate the visit in OPD. Record cancellations only after checking the request and any payment.",
          "বিলিংয়ে পেমেন্ট মিলিয়ে OPD-তে ভিজিট খুঁজুন। অনুরোধ ও পেমেন্ট যাচাই করে তবেই বাতিলের তথ্য দিন।"
        ],
        [
          "A processed booking may leave the active list. Check other statuses and OPD before creating a walk-in.",
          "প্রক্রিয়া শেষ হলে বুকিং সক্রিয় তালিকা থেকে সরতে পারে। সরাসরি ভিজিট তৈরির আগে অন্য স্ট্যাটাস ও OPD দেখুন।"
        ]
      ]
    },
    {
      "role": "DOCTOR_ASSISTANT",
      "screen": "doctor_assistant-opd-register",
      "t": [
        "Register a walk-in visit",
        "সরাসরি আসা রোগীর ভিজিট খুলুন"
      ],
      "path": "OPD → Register Visit",
      "rows": [
        [
          "First check that reception has not already checked in this patient.",
          "প্রথমে দেখুন রিসেপশন থেকে আগেই চেক-ইন হয়েছে কি না।"
        ],
        [
          "Search the mobile number, match the patient and choose Continue to visit.",
          "মোবাইল দিয়ে রোগী মিলিয়ে Continue to visit বাছুন।"
        ],
        [
          "Check Visit Date, Department and Slot Date. Choose the consultant and verify the displayed fee and visit type.",
          "Visit Date, Department ও Slot Date দেখুন। চিকিৎসক বেছে ফি ও ভিজিটের ধরন মিলিয়ে নিন।"
        ],
        [
          "Enter the patient’s reported concern in Chief Complaint and logistical details in Front Desk Note. Use Save Visit once.",
          "Chief Complaint-এ রোগীর বলা সমস্যা ও Front Desk Note-এ প্রয়োজনীয় তথ্য লিখে একবার Save Visit চাপুন।"
        ],
        [
          "Check the visit reference and payment state. Send it to billing or the nursing queue as shown.",
          "ভিজিট নম্বর ও পেমেন্ট দেখুন। প্রদর্শিত অবস্থার ভিত্তিতে বিলিং বা নার্সিং কিউতে পাঠান।"
        ],
        [
          "For a missing doctor, ask the administrator to check assignment and slots. The clinician signs the prescription.",
          "চিকিৎসক না থাকলে অ্যাডমিনকে দায়িত্ব ও স্লট পরীক্ষা করতে বলুন। প্রেসক্রিপশন চূড়ান্ত করবেন চিকিৎসক।"
        ]
      ]
    },
    {
      "role": "NURSE",
      "screen": "nurse-opd-nursing",
      "t": [
        "Record outpatient observations",
        "বহির্বিভাগে পর্যবেক্ষণ লিখুন"
      ],
      "path": "OPD → Nursing Assessment",
      "rows": [
        [
          "This queue shows visits awaiting vitals after payment and physical check-in.",
          "পেমেন্ট ও সরাসরি চেক-ইনের পর ভাইটাল বাকি থাকা রোগী এই তালিকায় আসেন।"
        ],
        [
          "Search the visit or serial. Match the patient and consultant before opening the vital entry.",
          "ভিজিট বা সিরিয়াল খুঁজুন। ভাইটাল এন্ট্রির আগে রোগী ও চিকিৎসক মেলান।"
        ],
        [
          "Enter measured BP, pulse, temperature, SpO₂, respiratory rate, weight and height in the units shown. Leave unmeasured values empty where allowed.",
          "মাপা রক্তচাপ, পালস, তাপমাত্রা, SpO₂, শ্বাসের হার, ওজন ও উচ্চতা দেখানো এককে লিখুন। না মাপলে অনুমতি অনুযায়ী ঘর ফাঁকা রাখুন।"
        ],
        [
          "Record pain, assigned triage category and observations under your unit’s procedure. Check values and apply the entry.",
          "বিভাগের নিয়মে ব্যথা, নির্ধারিত ট্রায়াজ ও পর্যবেক্ষণ লিখুন। তথ্য মিলিয়ে এন্ট্রি সংরক্ষণ করুন।"
        ],
        [
          "Refresh the queue and confirm that the pending entry has cleared. Tell the assigned clinician about any required follow-up.",
          "রিফ্রেশ করে ভাইটাল বাকি তালিকা থেকে রেকর্ডটি সরেছে কি না দেখুন। প্রয়োজনীয় ফলোআপ চিকিৎসককে জানান।"
        ],
        [
          "Missing visit? Verify payment and physical check-in with reception. Avoid opening another visit.",
          "ভিজিট না পেলে রিসেপশনে পেমেন্ট ও চেক-ইন মেলান। দ্বিতীয় ভিজিট খুলবেন না।"
        ]
      ]
    },
    {
      "role": "NURSE",
      "screen": "nurse-ipd-admit",
      "t": [
        "Admit a patient to a bed",
        "রোগী ভর্তি ও বেড বরাদ্দ"
      ],
      "path": "IPD → New Admission → Admit patient",
      "rows": [
        [
          "Use an authorized admission request. Confirm the bed is available with the receiving ward.",
          "অনুমোদিত ভর্তি অনুরোধ নিন। গ্রহীতা ওয়ার্ডের সঙ্গে বেডের প্রাপ্যতা মেলান।"
        ],
        [
          "Use Find Existing Patient. Match the patient ID and check for an open admission. Confirm emergency contact details.",
          "Find Existing Patient থেকে রোগী আইডি মেলান ও সক্রিয় ভর্তি দেখুন। জরুরি যোগাযোগ নিশ্চিত করুন।"
        ],
        [
          "In Admission Header enter department, admission time, reference and attending doctor. Use the recorded admission diagnosis.",
          "Admission Header-এ বিভাগ, ভর্তির সময়, রেফারেন্স ও দায়িত্বপ্রাপ্ত চিকিৎসক দিন। নথিভুক্ত রোগনির্ণয় লিখুন।"
        ],
        [
          "Choose the managed bed. Check the automatically filled ward, bed and daily charge. Review the advance with the cashier.",
          "তালিকা থেকে বেড বাছুন। স্বয়ংক্রিয়ভাবে আসা ওয়ার্ড, বেড ও দৈনিক চার্জ দেখুন। ক্যাশিয়ারের সঙ্গে অগ্রিম মেলান।"
        ],
        [
          "Review Admission Snapshot, choose Create Admission once and locate the new number in Admission List. Notify the receiving nurse.",
          "Admission Snapshot দেখে একবার Create Admission চাপুন। Admission List-এ নম্বর খুঁজে গ্রহীতা নার্সকে জানান।"
        ],
        [
          "If another admission took the bed, refresh availability and confirm an alternative with the ward before submitting.",
          "বেডটি অন্য রোগীর জন্য বরাদ্দ হয়ে গেলে তালিকা রিফ্রেশ করে ওয়ার্ডের সঙ্গে বিকল্প বেড নিশ্চিত করুন।"
        ]
      ]
    },
    {
      "role": "NURSE",
      "screen": "detail-nurse-ipd-admissions",
      "t": [
        "Document care and hand over a bed",
        "ভর্তি রোগীর সেবা লিখুন ও শিফট বুঝিয়ে দিন"
      ],
      "path": "IPD → Admission List",
      "rows": [
        [
          "Use the active admission for the current ward and bed. A discharged case is for review.",
          "বর্তমান ওয়ার্ড ও বেডের সক্রিয় ভর্তি রেকর্ড ব্যবহার করুন। ছাড়পত্র দেওয়া রেকর্ড শুধু পর্যালোচনা করুন।"
        ],
        [
          "Open the admission and confirm the patient number, ward and bed. Review the latest orders and movement timeline.",
          "ভর্তি রেকর্ড খুলে রোগী নম্বর, ওয়ার্ড ও বেড নিশ্চিত করুন। শেষ নির্দেশনা ও স্থানান্তরের ইতিহাস দেখুন।"
        ],
        [
          "Save the measured vitals and a dated nursing note. Review the saved time and author.",
          "ভাইটাল ও তারিখসহ নার্সিং নোট সংরক্ষণ করুন। সময় ও লেখকের নাম দেখুন।"
        ],
        [
          "Use the medication record for the authorized order. Record actual administration or the reason it was held, then check the history.",
          "অনুমোদিত নির্দেশের ওষুধের রেকর্ড খুলুন। কী দেওয়া হয়েছে বা কেন স্থগিত তা লিখে ইতিহাস দেখুন।"
        ],
        [
          "Hand over outstanding tasks to the next shift. For an approved move, confirm the receiving bed and check the updated timeline.",
          "পরের শিফটকে বাকি কাজ বুঝিয়ে দিন। অনুমোদিত স্থানান্তরে নতুন বেড নিশ্চিত করে ইতিহাস দেখুন।"
        ],
        [
          "A discharge request still needs the responsible team’s clearance. Check the current status before releasing a bed.",
          "ছাড়পত্রের অনুরোধে দায়িত্বপ্রাপ্ত দলের অনুমোদন লাগে। বেড খালি করার আগে বর্তমান অবস্থা দেখুন।"
        ]
      ]
    },
    {
      "role": "NURSE",
      "screen": "nurse-er-register",
      "t": [
        "Register an emergency arrival",
        "জরুরি বিভাগে আগমন নিবন্ধন"
      ],
      "path": "ER → Register ER Arrival",
      "rows": [
        [
          "Follow the emergency unit’s procedure while documenting arrival.",
          "আগমন নথিভুক্ত করার সময় জরুরি বিভাগের নিয়ম মেনে চলুন।"
        ],
        [
          "Search the patient and check for an open arrival. Confirm the identity available to the team.",
          "রোগী খুঁজে আগের সক্রিয় এন্ট্রি দেখুন। দলের কাছে থাকা পরিচয় যাচাই করুন।"
        ],
        [
          "Record actual arrival time, arrival mode and presenting complaint. Select the category and level assigned by the triage team.",
          "আগমনের প্রকৃত সময়, আসার মাধ্যম ও সমস্যা লিখুন। ট্রায়াজ দলের নির্ধারিত বিভাগ ও স্তর বাছুন।"
        ],
        [
          "Check the assigned nurse and use Save ER Arrival. Give the care team the ER reference and confirm it appears in the list.",
          "দায়িত্বপ্রাপ্ত নার্স দেখে Save ER Arrival চাপুন। দলকে ইআর নম্বর দিয়ে তালিকায় এন্ট্রি দেখুন।"
        ],
        [
          "If the identity is uncertain, follow the unit’s unidentified-patient procedure. Never guess another patient’s ID.",
          "পরিচয় অনিশ্চিত হলে বিভাগের অজ্ঞাত রোগীর নিয়ম অনুসরণ করুন। অনুমান করে অন্যের আইডি দেবেন না।"
        ]
      ]
    },
    {
      "role": "DOCTOR",
      "screen": "doctor-opd-queue",
      "t": [
        "Call the next patient",
        "পরের রোগীকে ডাকুন"
      ],
      "path": "OPD → Queue",
      "rows": [
        [
          "Confirm the consulting room and queue before announcing a number.",
          "সিরিয়াল ডাকার আগে চেম্বার ও কিউ যাচাই করুন।"
        ],
        [
          "Choose the correct doctor and counter. Check the waiting serials and current call.",
          "সঠিক চিকিৎসক ও কাউন্টার বাছুন। অপেক্ষমাণ সিরিয়াল ও বর্তমান ডাক দেখুন।"
        ],
        [
          "For announcements enable PA audio on the designated device, choose English or Bangla and use Test PA.",
          "নির্ধারিত ডিভাইসে PA audio চালু করে English বা Bangla বেছে Test PA চাপুন।"
        ],
        [
          "Use Call Next once. Check the displayed number and verify the person privately before opening the visit.",
          "একবার Call Next চাপুন। দেখানো নম্বর মিলিয়ে ব্যক্তিগতভাবে পরিচয় যাচাই করে ভিজিট খুলুন।"
        ],
        [
          "If there is no sound, check the selected counter and audio permissions. Recheck the current serial before calling another patient.",
          "শব্দ না হলে কাউন্টার ও অডিওর অনুমতি দেখুন। পরের রোগী ডাকার আগে বর্তমান সিরিয়াল দেখুন।"
        ]
      ]
    },
    {
      "role": "DOCTOR",
      "screen": "doctor-opd-visits",
      "t": [
        "Open the correct encounter",
        "সঠিক ভিজিট খুলুন"
      ],
      "path": "OPD → Visits",
      "rows": [
        [
          "Each visit belongs to a particular date and clinician.",
          "প্রতিটি ভিজিট নির্দিষ্ট তারিখ ও চিকিৎসকের সঙ্গে যুক্ত।"
        ],
        [
          "Filter by visit date, doctor, status and payment. Search the patient or visit reference.",
          "তারিখ, চিকিৎসক, স্ট্যাটাস ও পেমেন্ট বাছুন। রোগী বা ভিজিট নম্বর খুঁজুন।"
        ],
        [
          "Compare the patient ID, serial and visit type. Review the available nursing observations and history.",
          "রোগী আইডি, সিরিয়াল ও ভিজিটের ধরন মেলান। নার্সের পর্যবেক্ষণ ও ইতিহাস দেখুন।"
        ],
        [
          "From Actions choose Start Visit when offered. Use Open Prescription to continue an existing consultation.",
          "Actions থেকে সুযোগ থাকলে Start Visit চাপুন। চলমান ভিজিটে Open Prescription চাপুন।"
        ],
        [
          "If an action is locked, check assignment, check-in, payment and whether the visit is already complete.",
          "অ্যাকশন বন্ধ থাকলে দায়িত্ব, চেক-ইন, পেমেন্ট ও ভিজিট শেষ হয়েছে কি না দেখুন।"
        ]
      ]
    },
    {
      "role": "DOCTOR",
      "screen": "detail-doctor-opd-visits",
      "t": [
        "Draft, sign and amend a prescription",
        "প্রেসক্রিপশন লিখুন, চূড়ান্ত করুন ও সংশোধন করুন"
      ],
      "path": "OPD → Visits → Open Prescription",
      "rows": [
        [
          "Only the authorized clinician should finalize a prescription.",
          "শুধু অনুমোদিত চিকিৎসক প্রেসক্রিপশন চূড়ান্ত করবেন।"
        ],
        [
          "Check the patient and visit, then review history, vitals and allergies. Document the complaint, assessment and diagnosis.",
          "রোগী ও ভিজিট মিলিয়ে ইতিহাস, ভাইটাল ও অ্যালার্জি দেখুন। অভিযোগ, মূল্যায়ন ও রোগনির্ণয় লিখুন।"
        ],
        [
          "Use Add Medicine for each intended item. Confirm strength, directions, route, duration and quantity in the saved row.",
          "প্রতিটি ওষুধের জন্য Add Medicine চাপুন। সারিতে মাত্রা, নির্দেশনা, প্রয়োগপথ, সময়কাল ও পরিমাণ দেখুন।"
        ],
        [
          "Use Add Investigation and select Lab or Radiology. Check the chosen tests, enter advice and follow-up, then Save Draft.",
          "Add Investigation থেকে Lab বা Radiology বাছুন। পরীক্ষা মিলিয়ে পরামর্শ ও ফলোআপ লিখে Save Draft চাপুন।"
        ],
        [
          "Review the full draft, choose Finalize Prescription and check the signed version before Print Prescription.",
          "সম্পূর্ণ খসড়া দেখে Finalize Prescription চাপুন। Print Prescription-এর আগে চূড়ান্ত কপি দেখুন।"
        ],
        [
          "To correct a signed entry, use Unlock for editing if allowed, give the reason and Finalize Amendment. Escalate locked dispensed items to pharmacy.",
          "সংশোধনে অনুমতি থাকলে Unlock for editing চাপুন, কারণ লিখে Finalize Amendment করুন। বিতরণ করা ওষুধ লক থাকলে ফার্মেসিকে জানান।"
        ]
      ]
    },
    {
      "role": "DOCTOR",
      "screen": "form-doctor-ipd-admissions",
      "t": [
        "Review an admission and discharge",
        "ভর্তি ও ছাড়পত্র পর্যালোচনা"
      ],
      "path": "IPD → Admission List → Details",
      "rows": [
        [
          "Follow the same admission number through ward moves and discharge.",
          "ওয়ার্ড বদল ও ছাড়পত্র পর্যন্ত একই ভর্তি নম্বর অনুসরণ করুন।"
        ],
        [
          "Confirm the active admission, consultant and bed. Review orders, nursing notes, investigations and the latest observations.",
          "সক্রিয় ভর্তি, চিকিৎসক ও বেড মেলান। নির্দেশ, নার্সিং নোট, পরীক্ষা ও শেষ পর্যবেক্ষণ দেখুন।"
        ],
        [
          "Enter the dated doctor note and orders. Reopen the record to confirm the intended entries are visible to the care team.",
          "তারিখসহ চিকিৎসকের নোট ও নির্দেশ লিখুন। পুনরায় খুলে সেবাদল এন্ট্রিগুলো দেখতে পাচ্ছে কি না যাচাই করুন।"
        ],
        [
          "For discharge, review outstanding orders and enter the summary, disposition and follow-up. Submit the clinical stage and verify clearance status.",
          "ছাড়পত্রে বাকি নির্দেশ দেখে সারাংশ, পরবর্তী গন্তব্য ও ফলোআপ লিখুন। চিকিৎসার ধাপ জমা দিয়ে ছাড়পত্রের অবস্থা দেখুন।"
        ],
        [
          "Financial clearance and bed release may still be pending. Confirm the final status with the ward and billing teams.",
          "বিলের ছাড়পত্র ও বেড খালি করা বাকি থাকতে পারে। ওয়ার্ড ও বিলিং দলের সঙ্গে শেষ অবস্থা মেলান।"
        ]
      ]
    },
    {
      "role": "DOCTOR",
      "screen": "doctor-er",
      "t": [
        "Review the emergency board",
        "জরুরি বিভাগের বোর্ড দেখুন"
      ],
      "path": "ER → Live Emergency Board",
      "rows": [
        [
          "Use this board to find the current emergency encounter and coordinate the next handover.",
          "চলমান জরুরি ভিজিট খুঁজতে ও হস্তান্তর সমন্বয়ে এই বোর্ড দেখুন।"
        ],
        [
          "Refresh the board. Filter by acuity, status, zone, assigned clinician or wait time and match the ER reference and patient.",
          "বোর্ড রিফ্রেশ করুন। জরুরিতা, অবস্থা, জোন, চিকিৎসক বা অপেক্ষার সময় বেছে ইআর নম্বর ও রোগী মেলান।"
        ],
        [
          "Open the correct case and review documented triage, current assignment and pending orders. Confirm who is responsible before changing status.",
          "সঠিক কেস খুলে ট্রায়াজ, বর্তমান দায়িত্ব ও বাকি নির্দেশ দেখুন। অবস্থা বদলানোর আগে দায়িত্বপ্রাপ্ত ব্যক্তি নিশ্চিত করুন।"
        ],
        [
          "Update the case at the actual assessment, treatment or observation stage. Document the authorized disposition and confirm the receiving team has the reference.",
          "মূল্যায়ন, চিকিৎসা বা পর্যবেক্ষণের প্রকৃত পর্যায় লিখুন। অনুমোদিত পরবর্তী সিদ্ধান্ত নথিভুক্ত করে গ্রহীতা দলকে নম্বর দিন।"
        ],
        [
          "If a case disappears, use Clear Filters and check completed or transferred statuses. Confirm the existing ER record before Quick Register.",
          "কেস হারালে Clear Filters দিয়ে সমাপ্ত বা স্থানান্তরিত অবস্থা দেখুন। Quick Register-এর আগে আগের রেকর্ড যাচাই করুন।"
        ]
      ]
    },
    {
      "role": "SAVEON_VISITING_DOCTOR",
      "screen": "saveon_visiting_doctor-opd-queue",
      "t": [
        "Start a visiting session",
        "ভিজিটিং সেশন শুরু করুন"
      ],
      "path": "OPD → Queue → Visits",
      "rows": [
        [
          "Use your own linked staff login for your scheduled chamber.",
          "নির্ধারিত চেম্বারের জন্য নিজের সংযুক্ত স্টাফ অ্যাকাউন্ট ব্যবহার করুন।"
        ],
        [
          "Check your displayed name, branch, scheduled time and room. Confirm the fee and prescription header with the desk.",
          "নাম, শাখা, সময় ও কক্ষ দেখুন। ডেস্কে ফি ও প্রেসক্রিপশনের হেডার মেলান।"
        ],
        [
          "Choose your queue and counter. Call the next serial and open the matching visit under your own assignment.",
          "নিজের কিউ ও কাউন্টার বাছুন। পরের সিরিয়াল ডেকে নিজের দায়িত্বে থাকা ভিজিট খুলুন।"
        ],
        [
          "Follow the Doctor chapter to save a draft and finalize the prescription. Check your name and qualifications in the preview before printing.",
          "চিকিৎসক অধ্যায় অনুসারে খসড়া রেখে প্রেসক্রিপশন চূড়ান্ত করুন। প্রিন্টের আগে প্রিভিউতে নাম ও যোগ্যতা মেলান।"
        ],
        [
          "If your name appears only in the directory, ask Admin to verify the staff account, password setup, branch and doctor slots.",
          "শুধু ডিরেক্টরিতে নাম থাকলে অ্যাডমিনকে স্টাফ অ্যাকাউন্ট, পাসওয়ার্ড, শাখা ও স্লট দেখতে বলুন।"
        ]
      ]
    },
    {
      "role": "REFERRABLE_DOCTOR",
      "screen": "referrable_doctor-opd-visits",
      "t": [
        "Review a referral",
        "রেফারেল দেখুন"
      ],
      "path": "OPD → Visits",
      "rows": [
        [
          "This role provides limited visibility. Available actions depend on any additional assigned roles.",
          "এই ভূমিকায় সীমিত তথ্য দেখা যায়। অতিরিক্ত ভূমিকা থাকলে কাজের অনুমতি বদলাতে পারে।"
        ],
        [
          "Set the date and relevant doctor filter. Locate the authorized visit and verify two patient identifiers.",
          "তারিখ ও সংশ্লিষ্ট চিকিৎসক বাছুন। অনুমোদিত ভিজিট খুঁজে রোগীর দুটি পরিচয় মেলান।"
        ],
        [
          "Review the available visit status and recorded observations. Check the referral name against the request.",
          "ভিজিটের অবস্থা ও নথিভুক্ত পর্যবেক্ষণ দেখুন। অনুরোধের সঙ্গে রেফারেলের নাম মেলান।"
        ],
        [
          "Pass discrepancies and the visit reference to the responsible clinician or desk through the hospital’s approved channel.",
          "অমিল ও ভিজিট নম্বর হাসপাতালের অনুমোদিত মাধ্যমে দায়িত্বপ্রাপ্ত চিকিৎসক বা ডেস্ককে জানান।"
        ],
        [
          "Referral access alone does not authorize prescribing. Ask Admin to review your assignment if expected controls are absent.",
          "শুধু রেফারেল অনুমতিতে প্রেসক্রিপশন লেখা যায় না। প্রয়োজনীয় বোতাম না থাকলে অ্যাডমিনকে দায়িত্ব দেখতে বলুন।"
        ]
      ]
    },
    {
      "role": "PATIENT",
      "screen": "guest-auth-patient-register",
      "t": [
        "Create your portal account",
        "নিজের পোর্টাল অ্যাকাউন্ট খুলুন"
      ],
      "path": "Sign In → Create patient account",
      "rows": [
        [
          "Already have a login or hospital ID? Ask reception to check the link before creating a second account.",
          "লগইন বা হাসপাতালের আইডি আগে থেকে থাকলে আরেকটি অ্যাকাউন্ট খোলার আগে রিসেপশনকে সংযোগ যাচাই করতে বলুন।"
        ],
        [
          "Enter your full name, a username and an email you can access. Choose a private password.",
          "পুরো নাম, ব্যবহারকারীর নাম ও নিজের ইমেইল লিখুন। গোপন পাসওয়ার্ড দিন।"
        ],
        [
          "Add your phone, gender and age with the correct unit or date of birth. Check your address and emergency contact if supplied.",
          "ফোন, লিঙ্গ ও সঠিক এককসহ বয়স অথবা জন্মতারিখ দিন। ঠিকানা ও জরুরি যোগাযোগ দিলে সেগুলো মেলান।"
        ],
        [
          "Choose Create Account once. Sign in if prompted and check the name on My Portal.",
          "একবার Create Account চাপুন। প্রয়োজনে লগইন করে My Portal-এ নাম মেলান।"
        ],
        [
          "If a username or email already exists, use your existing login or ask reception for help. Keep your password private.",
          "নাম বা ইমেইল আগে ব্যবহৃত হলে আগের লগইন নিন বা রিসেপশনের সাহায্য নিন। পাসওয়ার্ড কাউকে দেবেন না।"
        ]
      ]
    },
    {
      "role": "PATIENT",
      "screen": "form-patient-portal",
      "t": [
        "Find a doctor and book a time",
        "চিকিৎসক খুঁজে সময় নিন"
      ],
      "path": "My Portal → Find Doctor",
      "rows": [
        [
          "Check whose profile is active before booking for yourself or a family member.",
          "নিজের বা পরিবারের জন্য বুকিংয়ের আগে কার প্রোফাইল সক্রিয় দেখুন।"
        ],
        [
          "Open Find Doctor or Book Appointment. Search by name or specialty and narrow the list by available filters.",
          "Find Doctor বা Book Appointment খুলুন। নাম বা বিশেষত্ব দিয়ে খুঁজে ফিল্টার ব্যবহার করুন।"
        ],
        [
          "Open Profile to check qualifications, location and fee. Choose Select to see available dates and slots.",
          "Profile-এ যোগ্যতা, স্থান ও ফি দেখুন। খালি তারিখ ও সময় দেখতে Select চাপুন।"
        ],
        [
          "Choose a time, check the visit details and confirm once. Follow the payment instructions shown.",
          "সময় বেছে ভিজিটের তথ্য দেখুন ও একবার নিশ্চিত করুন। দেখানো পেমেন্ট নির্দেশনা অনুসরণ করুন।"
        ],
        [
          "Open Appointments and save the booking reference, date and time for reception.",
          "Appointments খুলে বুকিং নম্বর, তারিখ ও সময় রিসেপশনের জন্য রাখুন।"
        ],
        [
          "If the appointment is missing, refresh and check the selected profile before trying again. A favorite doctor is a shortcut only.",
          "বুকিং না পেলে রিফ্রেশ করে নির্বাচিত প্রোফাইল দেখুন। Favorite শুধু চিকিৎসককে দ্রুত খুঁজতে সাহায্য করে।"
        ]
      ]
    },
    {
      "role": "PATIENT",
      "screen": "patient-portal",
      "t": [
        "Find a prescription or a report",
        "প্রেসক্রিপশন বা রিপোর্ট খুঁজুন"
      ],
      "path": "My Portal → Health Timeline",
      "rows": [
        [
          "Use the visit date and doctor to distinguish your records.",
          "তারিখ ও চিকিৎসকের নাম দিয়ে নিজের রেকর্ড চিহ্নিত করুন।"
        ],
        [
          "Check the patient name on Home and refresh records. Look in Health Timeline or open the quick actions.",
          "Home-এ রোগীর নাম দেখে রেকর্ড রিফ্রেশ করুন। Health Timeline বা দ্রুত কাজের তালিকা খুলুন।"
        ],
        [
          "Use View Prescriptions or View Reports and select the matching visit. Check the date, test and patient name again.",
          "View Prescriptions বা View Reports থেকে ভিজিট বাছুন। তারিখ, পরীক্ষা ও রোগীর নাম আবার দেখুন।"
        ],
        [
          "Open the released document. Where a download is available, save it to your private device and sign out on shared devices.",
          "প্রকাশিত নথি খুলুন। ডাউনলোড করা গেলে নিজের ডিভাইসে রাখুন। শেয়ার করা ডিভাইসে লগআউট করুন।"
        ],
        [
          "A pending or unpaid report can remain unavailable. Check your bill and contact report delivery with the order reference.",
          "কাজ বা পেমেন্ট বাকি থাকলে রিপোর্ট দেখা নাও যেতে পারে। বিল দেখে অর্ডার নম্বরসহ রিপোর্ট ডেস্কে যোগাযোগ করুন।"
        ]
      ]
    },
    {
      "role": "PATIENT",
      "screen": "detail-patient-portal",
      "t": [
        "Check bills, family access and support",
        "বিল, পরিবারের প্রোফাইল ও সহায়তা"
      ],
      "path": "My Portal → More Actions",
      "rows": [
        [
          "Quick Actions brings together personal records and hospital contacts.",
          "Quick Actions-এ ব্যক্তিগত রেকর্ড ও হাসপাতালের যোগাযোগ একসঙ্গে পাবেন।"
        ],
        [
          "Open View Bills. Match the invoice number and date, then compare total, paid and due with your receipt.",
          "View Bills খুলুন। বিল নম্বর ও তারিখ মিলিয়ে মোট, জমা ও বাকি রসিদের সঙ্গে দেখুন।"
        ],
        [
          "Use Documents for available files. In Family Profiles check the selected person before reading or downloading any record.",
          "নথির জন্য Documents দেখুন। Family Profiles-এ কোনো রেকর্ড পড়া বা নামানোর আগে সঠিক ব্যক্তি বাছুন।"
        ],
        [
          "Use Request Support to describe a mismatch and give the booking or bill reference. Hospital Info contains contact information.",
          "অমিল হলে Request Support-এ সমস্যার বিবরণ ও বুকিং বা বিল নম্বর দিন। Hospital Info-তে যোগাযোগের তথ্য আছে।"
        ],
        [
          "If you see someone else’s record unexpectedly, close it without downloading and report the account mismatch to the hospital.",
          "অপ্রত্যাশিতভাবে অন্যের রেকর্ড এলে ডাউনলোড না করে বন্ধ করুন ও হাসপাতালকে জানান।"
        ]
      ]
    },
    {
      "role": "BILLING_STAFF",
      "screen": "detail-super_admin-billing-create",
      "t": [
        "Start a bill from a prescription",
        "প্রেসক্রিপশন থেকে বিল শুরু করুন"
      ],
      "path": "Billing → Create Invoice → Patient",
      "rows": [
        [
          "The three stages are Patient, Items and Payment. Use one invoice per intended transaction.",
          "তিনটি ধাপ হলো Patient, Items ও Payment। একই লেনদেনের জন্য একবার বিল করুন।"
        ],
        [
          "Use Bill from prescription. Scan the prescription or enter the phone or patient ID (MRN) and choose Find. If several patients share a number, select the correct person.",
          "Bill from prescription-এ প্রেসক্রিপশন স্ক্যান করুন অথবা ফোন বা রোগী আইডি (MRN) লিখে Find চাপুন। একই নম্বরে একাধিক রোগী এলে সঠিক ব্যক্তি বাছুন।"
        ],
        [
          "Check the visit, patient and referring doctor. Review the unbilled tests and medicines before choosing Tests only, Medicines only or Both.",
          "ভিজিট, রোগী ও রেফারকারী চিকিৎসক দেখুন। বিল হয়নি এমন পরীক্ষা ও ওষুধ দেখে Tests only, Medicines only অথবা Both নিন।"
        ],
        [
          "On the Items screen match unresolved rows to the correct catalog record. If a service is outside your role, arrange a handover to the appropriate desk.",
          "Items ধাপে অমিল থাকা সারি সঠিক ক্যাটালগ রেকর্ডের সঙ্গে মেলান। অনুমতির বাইরে কোনো সেবা থাকলে সংশ্লিষ্ট ডেস্কে পাঠান।"
        ],
        [
          "Compare the imported quantities with the prescription. Remove unwanted lines before reviewing payment. Confirm the prescription reference remains correct.",
          "প্রেসক্রিপশনের সঙ্গে পরিমাণ মেলান। পেমেন্টের আগে অপ্রয়োজনীয় সারি সরান। প্রেসক্রিপশন নম্বর আবার দেখুন।"
        ],
        [
          "If no unbilled items are found, check whether the prescription is final and whether a bill already exists. Use direct billing for a separate authorized order.",
          "বিল করার আইটেম না এলে প্রেসক্রিপশন চূড়ান্ত হয়েছে কি না ও আগেই বিল হয়েছে কি না দেখুন। আলাদা অনুমোদিত অর্ডারের জন্য সরাসরি বিল করুন।"
        ]
      ]
    },
    {
      "role": "BILLING_STAFF",
      "screen": "billing-items",
      "t": [
        "Check test codes and item prices",
        "পরীক্ষার কোড ও মূল্য মেলান"
      ],
      "path": "Create Invoice → Items → Services and items",
      "rows": [
        [
          "For a direct bill use the Mobile Number field under patient intake, select the existing patient and choose Continue to items.",
          "সরাসরি বিলে রোগী অংশের Mobile Number দিয়ে আগের রোগী বেছে Continue to items চাপুন।"
        ],
        [
          "Match the name and patient number in the top bar. Use Change patient if the wrong family member is selected.",
          "উপরের বারে রোগীর নাম ও নম্বর মেলান। ভুল সদস্য হলে Change patient চাপুন।"
        ],
        [
          "In Service, enter a test name or code and select the exact catalog result. Compare the displayed code and price with the order.",
          "Service-এ পরীক্ষা বা কোড লিখে তালিকা থেকে সঠিক ফল বাছুন। প্রদর্শিত কোড ও দর অর্ডারের সঙ্গে মেলান।"
        ],
        [
          "Choose Normal, Urgent or STAT under each test. You can mix them on one bill. Check the price and hours for each selection before posting. The estimate starts when the invoice is posted. If no time is listed, confirm it with the department.",
          "প্রতি পরীক্ষার নিচে Priority থেকে Normal, Urgent বা STAT বাছুন। একই বিলে আলাদা অগ্রাধিকার রাখা যায়। প্রতিটির দাম ও সময় দেখে বিল পোস্ট করুন। বিল পোস্টের সময় থেকে রিপোর্টের আনুমানিক সময় গণনা হয়। সময় দেওয়া না থাকলে সংশ্লিষ্ট বিভাগে নিশ্চিত করুন।"
        ],
        [
          "Use the up and down arrows to highlight a service. Press Enter to select it and start the next row. Check Quantity and Amount. Enter any approved item discount as a percentage or BDT amount.",
          "ওপর ও নিচের তীর চেপে সার্ভিস বাছুন। Enter চাপলে সেটি যোগ হয়ে পরের সারি খুলবে। Quantity ও Amount দেখুন। অনুমোদিত আইটেমের ছাড় শতাংশে বা টাকায় দিন।"
        ],
        [
          "Confirm the item count and subtotal, remove any duplicate rows and choose Review payment.",
          "আইটেম সংখ্যা ও উপমোট দেখে পুনরাবৃত্তি সরান। Review payment চাপুন।"
        ],
        [
          "Open Referral and internal notes. First, Second and Third referral are all optional. In each slot, search by code, name or degree and select a match, or choose a staff doctor. Only the first referral affects the referral amount.",
          "Referral and internal notes খুলুন। First, Second ও Third referral-এর যেকোনোটি খালি রাখতে পারেন। প্রতিটি ঘরে কোড, নাম বা ডিগ্রি দিয়ে খুঁজে একজনকে বাছুন অথবা স্টাফ ডাক্তার বাছুন। শুধু প্রথম রেফারেলটি টাকার হিসাবে ধরা হয়।"
        ],
        [
          "If an investigation is missing, check its catalog status and billing permission with Admin. Avoid using a similarly named test as a substitute.",
          "পরীক্ষা না এলে অ্যাডমিনকে ক্যাটালগের অবস্থা ও বিলিং অনুমতি দেখতে বলুন। কাছাকাছি নামের অন্য পরীক্ষা নেবেন না।"
        ]
      ]
    },
    {
      "role": "BILLING_STAFF",
      "screen": "billing-payment",
      "t": [
        "Take a split payment and post",
        "একাধিক মাধ্যমে টাকা নিয়ে বিল জমা"
      ],
      "path": "Create Invoice → Payment → Review and payment",
      "rows": [
        [
          "Compare Grand total, Previously paid and the amount still outstanding before accepting funds.",
          "টাকা নেওয়ার আগে Grand total, Previously paid ও বাকি অর্থ মেলান।"
        ],
        [
          "Review selected items. The invoice discount applies only to eligible amounts after item discounts. Fixed-price items keep their full price. Enter the approved reason under Discount and billing classification.",
          "Review selected items খুলুন। আইটেমের ছাড় বাদ দিয়ে শুধু ছাড়যোগ্য অংশে ইনভয়েসের ছাড় হিসাব হয়। Fixed price আইটেমের দাম একই থাকে। Discount and billing classification-এ অনুমোদিত কারণ লিখুন।"
        ],
        [
          "Cash fills Amount and Cash received with the available balance. Edit Amount for partial payment. If the patient gives more, enter the actual Cash received and check Change. For other methods enter the amount and required reference.",
          "Cash বাছলে Amount ও Cash received-এ পরিশোধযোগ্য বাকি টাকা বসবে। আংশিক পেমেন্টে Amount বদলান। রোগী বেশি দিলে Cash received-এ প্রাপ্ত টাকা লিখে Change মেলান। অন্য মাধ্যমে টাকার অঙ্ক ও প্রয়োজনীয় রেফারেন্স দিন।"
        ],
        [
          "For a split, enter each portion separately. Compare Current settled payment, Pending / unconfirmed and Outstanding after settlement. Check Projected status.",
          "ভাগ করে নিলে প্রতিটি অংশ আলাদা লিখুন। Current settled payment, Pending / unconfirmed ও Outstanding after settlement মেলান। Projected status দেখুন।"
        ],
        [
          "Check the patient and balance, then select Post Invoice once. Review the three copies in Invoice Preview. Select Print Invoice to print. For test stickers, open Sample Collection.",
          "রোগী ও বাকি দেখে একবার Post Invoice চাপুন। Invoice Preview-তে তিনটি কপি মিলিয়ে Print Invoice চাপুন। টেস্টের স্টিকার পেতে Sample Collection খুলুন।"
        ],
        [
          "A pending transfer needs confirmation. Check the transaction with the cashier before collecting the same amount again.",
          "অপেক্ষমাণ ট্রান্সফার নিশ্চিত করতে হয়। একই টাকা আবার নেওয়ার আগে ক্যাশিয়ারের সঙ্গে লেনদেন যাচাই করুন।"
        ]
      ]
    },
    {
      "role": "BILLING_STAFF",
      "screen": "billing_staff-billing-due-payments",
      "t": [
        "Collect a full or partial balance",
        "সম্পূর্ণ বা আংশিক বকেয়া নিন"
      ],
      "path": "Billing → Due Payment List",
      "rows": [
        [
          "This queue contains posted invoices with a positive balance.",
          "এই তালিকায় শুধু চূড়ান্ত করা বকেয়া বিল থাকে।"
        ],
        [
          "Search by reference or patient. Compare the invoice date, patient and due with the original receipt, then select Open.",
          "রেফারেন্স বা রোগী দিয়ে খুঁজুন। তারিখ, রোগী ও বাকি আগের রসিদের সঙ্গে মিলিয়ে Open চাপুন।"
        ],
        [
          "Open Collect Payment. Enter the amount received, method and transaction details. Recheck the amount before submitting once.",
          "Collect Payment খুলুন। প্রাপ্ত অর্থ, মাধ্যম ও লেনদেনের তথ্য লিখুন। পরিমাণ দেখে একবার জমা দিন।"
        ],
        [
          "Verify the new receipt, paid amount and reduced due. Print the updated bill. A fully paid invoice leaves the due list.",
          "নতুন রসিদ, জমা ও কমে যাওয়া বাকি মেলান। হালনাগাদ বিল প্রিন্ট করুন। পরিশোধ হলে বিলটি বকেয়া তালিকা থেকে সরে যায়।"
        ],
        [
          "If payment appears twice or a receipt is missing, check transaction history and ask the supervisor to reconcile it before collecting more.",
          "পেমেন্ট দুবার দেখালে বা রসিদ না পেলে ইতিহাস দেখুন। আরও টাকা নেওয়ার আগে সুপারভাইজারকে হিসাব মেলাতে বলুন।"
        ]
      ]
    },
    {
      "role": "BILLING_STAFF",
      "screen": "billing_staff-billing-list",
      "t": [
        "Correct a bill or process a return",
        "বিল সংশোধন বা ফেরত"
      ],
      "path": "Billing → Billing List → Open",
      "rows": [
        [
          "A correction, return credit and cash refund have different effects. Check your authorization and the original receipt first.",
          "সংশোধন, ফেরতের ক্রেডিট ও অর্থ ফেরতের প্রভাব আলাদা। আগে নিজের অনুমতি ও মূল রসিদ দেখুন।"
        ],
        [
          "Open the invoice and inspect its items, discounts, receipts, earlier credits and refund history.",
          "বিল খুলে আইটেম, ছাড়, রসিদ, আগের ক্রেডিট ও ফেরতের ইতিহাস দেখুন।"
        ],
        [
          "To correct permitted details, open Correct invoice details or discount, enter the approved change and reason, then Save audited correction.",
          "অনুমোদিত সংশোধনে Correct invoice details or discount খুলে পরিবর্তন ও কারণ লিখে Save audited correction চাপুন।"
        ],
        [
          "For an eligible return select the original item and quantity. Check the calculated credit and any refundable surplus with the supervisor.",
          "ফেরতযোগ্য মূল আইটেম ও পরিমাণ বাছুন। গণনা করা ক্রেডিট ও ফেরতযোগ্য অতিরিক্ত অর্থ সুপারভাইজারের সঙ্গে মেলান।"
        ],
        [
          "For an approved payout record the actual refund method, amount and reason once. Check the balance and print the return or refund voucher.",
          "অনুমোদিত অর্থ ফেরতের মাধ্যম, পরিমাণ ও কারণ একবার লিখুন। ব্যালেন্স মিলিয়ে ফেরতের ভাউচার প্রিন্ট করুন।"
        ],
        [
          "If a control is unavailable, check the invoice state and approval rules. Do not issue a second refund for an existing credit.",
          "বোতাম না এলে বিলের অবস্থা ও অনুমোদনের নিয়ম দেখুন। একই ক্রেডিটের জন্য দুবার অর্থ ফেরত দেবেন না।"
        ]
      ]
    },
    {
      "role": "BILLING_STAFF",
      "screen": "detail-billing_staff-billing-list",
      "t": [
        "Print on Save On A5 paper",
        "সেভ অন এ৫ কাগজে বিল প্রিন্ট"
      ],
      "path": "Billing → Open invoice → Print Invoice",
      "rows": [
        [
          "Use A5 portrait, 148 × 210 mm. The logo area and patient block occupy about the first two inches.",
          "এ৫ পোর্ট্রেট কাগজের মাপ ১৪৮ × ২১০ মিমি। প্রথম প্রায় দুই ইঞ্চিতে লোগো ও রোগীর তথ্য থাকে।"
        ],
        [
          "A5 preprinted leaves the top 34 mm blank for the hospital letterhead and title on every page. Printing starts with Bill No. The first test usually starts about 51 mm from the top. Use A5 plain paper to print the letterhead and title on blank sheets.",
          "A5 preprinted নিলে প্রতি পৃষ্ঠার ওপরের ৩৪ মিমি ফাঁকা থাকে। হাসপাতালের হেডার ও শিরোনাম কাগজে আগেই ছাপা আছে বলে প্রিন্ট শুরু হয় Bill No. থেকে। পরীক্ষার তালিকা সাধারণত ওপর থেকে প্রায় ৫১ মিমিতে শুরু হয়। সাদা কাগজে হেডার ও শিরোনামসহ ছাপতে A5 plain paper নিন।"
        ],
        [
          "Office + Lab + Patient is selected by default. Each copy starts on a new sheet. For a reprint, select a single copy or Office + Patient.",
          "প্রথমেই Office + Lab + Patient বাছাই করা থাকে। প্রতিটি কপি আলাদা শিটে শুরু হয়। আবার প্রিন্ট করতে চাইলে নির্দিষ্ট একটি কপি অথবা Office + Patient বাছুন।"
        ],
        [
          "Each test shows its own estimate. When all times are known, Report delivery defaults to the last report time. Changes to this field and Printed remarks apply to this print only.",
          "প্রতি পরীক্ষার পাশে আনুমানিক সময় দেখুন। সব সময় জানা থাকলে শেষ রিপোর্টের সময় Report delivery-তে নিজে থেকেই আসবে। এই সময় বা Printed remarks বদলালে শুধু ওই প্রিন্টে প্রযোজ্য হবে।"
        ],
        [
          "Select Print Invoice. In the printer dialog choose A5, portrait, 100% scale, default margins, one copy and single-sided printing. Turn browser headers and footers off.",
          "Print Invoice চাপুন। প্রিন্টারে A5, পোর্ট্রেট, ১০০% স্কেল, ডিফল্ট মার্জিন, এক কপি ও একপিঠ বাছুন। ব্রাউজারের হেডার ও ফুটার বন্ধ রাখুন।"
        ],
        [
          "Check the alignment on the first sheet and the copy name below each barcode. Keep the Office Copy at the desk, send the Lab Copy to the lab and give the Patient Copy to the patient.",
          "প্রথম শিটে ছাপার অবস্থান ও প্রতিটি বারকোডের নিচে কপির নাম মিলিয়ে নিন। Office Copy ডেস্কে রাখুন, Lab Copy ল্যাবে পাঠান এবং Patient Copy রোগীকে দিন।"
        ],
        [
          "If text overlaps the logo or footer, check the tray, feed direction and scaling with one test sheet before a batch print.",
          "লেখা লোগো বা ফুটারে উঠলে এক শিটে ট্রে, কাগজ ঢোকানোর দিক ও স্কেল যাচাই করে তারপর একসঙ্গে প্রিন্ট দিন।"
        ]
      ]
    },
    {
      "role": "BILLING_STAFF",
      "screen": "billing_staff-billing-operations",
      "t": [
        "Hand over the cash drawer",
        "শিফট শেষে নগদ হস্তান্তর"
      ],
      "path": "Billing → Billing Operations → Cash handover",
      "rows": [
        [
          "Expected cash is unhanded cash receipts less recorded cash refunds.",
          "প্রত্যাশিত নগদ হলো হস্তান্তর না হওয়া নগদ রসিদ থেকে নথিভুক্ত নগদ ফেরত বাদ দিলে যা থাকে।"
        ],
        [
          "Refresh My cash handover. Compare the receipt and refund counts with your shift records. Keep card and bank payments separate.",
          "My cash handover রিফ্রেশ করুন। শিফটের রসিদ ও ফেরতের সংখ্যা মেলান। কার্ড ও ব্যাংকের অর্থ আলাদা রাখুন।"
        ],
        [
          "Select Receiving supervisor. Count the actual cash and enter Counted cash. Explain differences in Count and variance notes.",
          "Receiving supervisor বাছুন। টাকা গুনে Counted cash লিখুন। অমিলের কারণ Count and variance notes-এ দিন।"
        ],
        [
          "Use Submit cash handover and check Cash custody history for the status, receipt and acknowledgment.",
          "Submit cash handover চাপুন। Cash custody history-তে স্ট্যাটাস, রসিদ ও প্রাপ্তি স্বীকার দেখুন।"
        ],
        [
          "If acknowledgment is pending, give the receiver the handover reference. Avoid submitting the same cash twice.",
          "প্রাপ্তি স্বীকার বাকি থাকলে গ্রহীতাকে হস্তান্তর নম্বর দিন। একই অর্থ দুবার জমা দেবেন না।"
        ]
      ]
    },
    {
      "role": "LAB_TECHNICIAN",
      "screen": "lab_technician-sample-collection",
      "t": [
        "Collect and track a specimen",
        "নমুনা সংগ্রহ ও অনুসরণ"
      ],
      "path": "Laboratory → Sample Collection",
      "rows": [
        [
          "Type a mobile number and select the patient from the suggestions. Check the patient ID, latest invoice and tests. To open a specific bill, enter its invoice number and press Enter.",
          "মোবাইল নম্বর লিখে তালিকা থেকে রোগী বাছুন। রোগীর আইডি, সর্বশেষ বিল ও টেস্টগুলো মিলিয়ে নিন। নির্দিষ্ট বিল দেখতে ইনভয়েস নম্বর লিখে Enter চাপুন।"
        ],
        [
          "Each test starts on a separate sticker. To print several codes together, tick those rows from the same department and choose Combine selected. Separate restores individual stickers.",
          "শুরুতে প্রতি টেস্টের জন্য আলাদা স্টিকার থাকে। এক স্টিকারে একাধিক কোড দিতে একই বিভাগের টেস্টগুলো টিক দিয়ে Combine selected চাপুন। আবার আলাদা করতে Separate চাপুন।"
        ],
        [
          "Choose Preview all stickers or tick rows and choose Preview selected. Check the patient ID and tests, then select Print stickers. You can print before Collect. Printing leaves collection status unchanged.",
          "Preview all stickers চাপুন অথবা কয়েকটি সারি টিক দিয়ে Preview selected চাপুন। রোগীর আইডি ও টেস্ট মিলিয়ে Print stickers চাপুন। Collect করার আগেও প্রিন্ট করা যায়। এতে সংগ্রহের অবস্থা বদলায় না।"
        ],
        [
          "Scan a sticker in the lookup field and press Enter to see its linked tests. Check the patient and order before recording collection with Collect.",
          "স্টিকার স্ক্যান করে Enter চাপলে ওই স্টিকারের টেস্টগুলো দেখাবে। রোগী ও অর্ডার মিলিয়ে সংগ্রহের তথ্য নথিভুক্ত করতে Collect চাপুন।"
        ],
        [
          "Record handover and receipt at the respective steps. Use Reprint label for the same specimen only after checking its number.",
          "হস্তান্তর ও গ্রহণের সময় নিজ নিজ ধাপ নথিভুক্ত করুন। একই নমুনার নম্বর দেখে প্রয়োজনে Reprint label নিন।"
        ],
        [
          "For a rejected sample record the reason and use the repeat workflow for a new collection. Keep the original history.",
          "বাতিল নমুনার কারণ লিখে নতুন সংগ্রহের জন্য পুনরায় সংগ্রহের ধাপ ব্যবহার করুন। পুরোনো ইতিহাস রাখুন।"
        ]
      ]
    },
    {
      "role": "LAB_TECHNICIAN",
      "screen": "detail-lab_technician-laboratory",
      "t": [
        "Enter and review a laboratory result",
        "ল্যাব ফল লিখুন ও যাচাই করুন"
      ],
      "path": "Laboratory → Open Workbench",
      "rows": [
        [
          "The Priority sort shows unfinished STAT orders first, followed by Urgent and routine tests. Check the report due time on each card and confirm any missing estimate with the department.",
          "Priority অনুযায়ী সাজালে অসম্পূর্ণ STAT অর্ডার আগে, তারপর Urgent ও সাধারণ পরীক্ষা দেখা যায়। প্রতিটি কার্ডে রিপোর্টের সময় দেখুন। সময় না থাকলে বিভাগে নিশ্চিত করুন।"
        ],
        [
          "Use the workflow timeline to check collection, completion and verification separately.",
          "টাইমলাইনে সংগ্রহ, কাজ শেষ ও যাচাই আলাদাভাবে দেখুন।"
        ],
        [
          "Select the order and compare patient, specimen number, requested tests and collection time.",
          "অর্ডার বেছে রোগী, নমুনা নম্বর, নির্ধারিত পরীক্ষা ও সংগ্রহের সময় মেলান।"
        ],
        [
          "Set the actual status to Collected or In Progress as applicable. Enter Sample Note and Result from the approved source.",
          "কাজ অনুযায়ী Collected বা In Progress নিন। অনুমোদিত উৎস থেকে Sample Note ও Result লিখুন।"
        ],
        [
          "Check the values, units and order. Use Save Laboratory Update and reopen the result. Set Completed when the work is complete.",
          "মান, একক ও অর্ডার মিলিয়ে Save Laboratory Update চাপুন। ফল আবার দেখুন। কাজ শেষ হলে Completed দিন।"
        ],
        [
          "Only the authorized reviewer sets Verified. For a discrepancy, stop release and refer the order and specimen numbers to the reviewer.",
          "অনুমোদিত পর্যালোচকই Verified দেবেন। অমিল হলে প্রকাশ স্থগিত রেখে অর্ডার ও নমুনা নম্বর তাঁকে জানান।"
        ]
      ]
    },
    {
      "role": "RADIOLOGY_TECHNICIAN",
      "screen": "radiology_technician-radiology",
      "t": [
        "Track an imaging request",
        "ইমেজিং অনুরোধ অনুসরণ করুন"
      ],
      "path": "Radiology → Imaging Queue",
      "rows": [
        [
          "Check the STAT or Urgent label and the report due time on the order card. Choose Priority to return to the default queue order after sorting by another field.",
          "অর্ডার কার্ডে STAT বা Urgent লেখা এবং রিপোর্টের সময় দেখুন। অন্যভাবে সাজানোর পর আগের ক্রমে ফিরতে Priority বাছুন।"
        ],
        [
          "Work from the imaging order and its linked study.",
          "ইমেজিং অর্ডার ও সংশ্লিষ্ট স্টাডি থেকে কাজ করুন।"
        ],
        [
          "Select a ready case. Match the patient ID, examination, instructions and visit reference before opening the workbench.",
          "প্রস্তুত কেস বাছুন। ওয়ার্কবেঞ্চ খোলার আগে রোগী আইডি, পরীক্ষা, নির্দেশ ও ভিজিট নম্বর মেলান।"
        ],
        [
          "Record the actual progress. Use Open Viewer when a PACS study is linked and verify that the study belongs to this patient.",
          "প্রকৃত অগ্রগতি লিখুন। PACS-এর স্টাডি যুক্ত থাকলে Open Viewer খুলে রোগী মেলান।"
        ],
        [
          "Enter the authorized report details, use Save Radiology Update and check the status. Route a reported case for authorized verification.",
          "অনুমোদিত রিপোর্টের তথ্য দিয়ে Save Radiology Update চাপুন। স্ট্যাটাস দেখে যাচাইয়ের জন্য পাঠান।"
        ],
        [
          "If the study is missing or belongs to another patient, pause and report the order and study references to the imaging lead.",
          "স্টাডি না থাকলে বা অন্যের হলে কাজ থামিয়ে ইমেজিং প্রধানকে অর্ডার ও স্টাডির নম্বর জানান।"
        ]
      ]
    },
    {
      "role": "REPORT_DELIVERY",
      "screen": "report_delivery-report-delivery",
      "t": [
        "Release a verified report",
        "যাচাই করা রিপোর্ট বিতরণ"
      ],
      "path": "Report Delivery → Report delivery lookup",
      "rows": [
        [
          "Start by selecting a status card. The search is limited to the current branch.",
          "প্রথমে একটি স্ট্যাটাস কার্ড বাছুন। অনুসন্ধান বর্তমান শাখায় সীমিত।"
        ],
        [
          "Refresh metrics. Choose Ready Print, Billing Due, Pending TAT or Delivered Today before scanning.",
          "মেট্রিক রিফ্রেশ করে স্ক্যানের আগে Ready Print, Billing Due, Pending TAT বা Delivered Today বাছুন।"
        ],
        [
          "Scan or enter the patient ID or mobile and select Search reports. Verify the recipient’s authority and the patient’s identity.",
          "রোগী আইডি বা মোবাইল স্ক্যান বা লিখে Search reports চাপুন। গ্রহীতার অনুমতি ও রোগীর পরিচয় মেলান।"
        ],
        [
          "Check the test, date and verification. For ready reports print the correct documents, check every page and record handover where prompted.",
          "পরীক্ষা, তারিখ ও যাচাই দেখুন। প্রস্তুত রিপোর্ট প্রিন্ট করে প্রতি পৃষ্ঠা মেলান ও চাওয়া হলে হস্তান্তর লিখুন।"
        ],
        [
          "Send billing holds to the cashier. For Pending TAT share the displayed estimate. Check Delivered Today before a reprint.",
          "বিল বাকি থাকলে ক্যাশিয়ারের কাছে পাঠান। Pending TAT হলে দেখানো সম্ভাব্য সময় জানান। পুনর্মুদ্রণের আগে Delivered Today দেখুন।"
        ]
      ]
    },
    {
      "role": "PHARMACIST",
      "screen": "form-pharmacist-pharmacy-dispense",
      "t": [
        "Dispense from a prescription",
        "প্রেসক্রিপশন থেকে ওষুধ বিতরণ"
      ],
      "path": "Pharmacy → Dispense → Workbench",
      "rows": [
        [
          "Trace every issue back to the prescription and stock batch.",
          "প্রতিটি বিতরণ প্রেসক্রিপশন ও স্টকের ব্যাচের সঙ্গে মেলান।"
        ],
        [
          "Open the patient’s prescription from the queue. Check identity, prescribed item, quantity and previous issues.",
          "কিউ থেকে প্রেসক্রিপশন খুলে রোগী, ওষুধ, পরিমাণ ও আগের বিতরণ দেখুন।"
        ],
        [
          "Select the matching stock and batch. Verify the expiry, available balance and Issue Qty against the unissued amount.",
          "সঠিক স্টক ও ব্যাচ বাছুন। মেয়াদ, মজুত ও Issue Qty বাকি পরিমাণের সঙ্গে মেলান।"
        ],
        [
          "Review the note and estimated total. Choose Dispense Medicine once and confirm the issue in history before handover.",
          "নোট ও আনুমানিক মোট দেখে একবার Dispense Medicine চাপুন। দেওয়ার আগে ইতিহাসে বিতরণ দেখুন।"
        ],
        [
          "For a return, open the original issue from the queue and use Return Workspace with return permission. Refer a prescription mismatch to the clinician.",
          "ফেরতের অনুমতি থাকলে কিউ থেকে মূল বিতরণ খুলে Return Workspace নিন। প্রেসক্রিপশনে অমিল হলে চিকিৎসককে জানান।"
        ]
      ]
    },
    {
      "role": "PHARMACIST",
      "screen": "pharmacist-pharmacy-sales",
      "t": [
        "Record a counter sale",
        "কাউন্টার বিক্রয় নথিভুক্ত করুন"
      ],
      "path": "Pharmacy → Sales",
      "rows": [
        [
          "Check whether the medicine was already billed or dispensed before posting a sale.",
          "বিক্রয় জমা দেওয়ার আগে ওষুধের বিল বা বিতরণ আগেই হয়েছে কি না দেখুন।"
        ],
        [
          "Select the customer and add each medicine. Match the batch, quantity, price and available stock.",
          "ক্রেতা বেছে প্রতিটি ওষুধ যোগ করুন। ব্যাচ, পরিমাণ, দর ও মজুত মেলান।"
        ],
        [
          "Review subtotal, authorized discount and net payable. Enter Amount actually received and the collection channel.",
          "উপমোট, অনুমোদিত ছাড় ও নিট মূল্য দেখে Amount actually received ও অর্থ গ্রহণের মাধ্যম দিন।"
        ],
        [
          "Choose the mobile provider when applicable. Use Post Sale once and check the receipt and stock balance.",
          "প্রযোজ্য হলে মোবাইল সেবাদাতা বাছুন। একবার Post Sale দিয়ে রসিদ ও মজুত দেখুন।"
        ],
        [
          "Zero received creates a credit sale. Check authorization for credit before posting.",
          "প্রাপ্তি শূন্য হলে বাকিতে বিক্রয় হয়। জমা দেওয়ার আগে বাকির অনুমোদন দেখুন।"
        ]
      ]
    },
    {
      "role": "PHARMACIST",
      "screen": "pharmacist-pharmacy-purchases",
      "t": [
        "Receive purchased medicines",
        "কেনা ওষুধ গ্রহণ"
      ],
      "path": "Pharmacy → Purchases",
      "rows": [
        [
          "Use the supplier invoice and physical batch markings together.",
          "সরবরাহকারীর চালান ও প্যাকেটের ব্যাচ একসঙ্গে মিলিয়ে নিন।"
        ],
        [
          "Search the supplier reference to avoid duplicates. Open Record Purchase and choose the supplier and medicine.",
          "চালান নম্বর খুঁজে পুনরাবৃত্তি এড়ান। Record Purchase খুলে সরবরাহকারী ও ওষুধ বাছুন।"
        ],
        [
          "Enter batch, expiry, purchased quantity, bonus quantity where applicable, cost and sale price.",
          "ব্যাচ, মেয়াদ, কেনা পরিমাণ, প্রযোজ্য বোনাস, ক্রয় ও বিক্রয়মূল্য লিখুন।"
        ],
        [
          "Compare the total with the invoice before saving. Check the purchase list and the batch quantity in stock.",
          "সংরক্ষণের আগে চালানের মোট মেলান। ক্রয়তালিকা ও স্টকে ব্যাচের পরিমাণ দেখুন।"
        ],
        [
          "For a wrong batch or expiry, isolate the affected entry for review and give the purchase reference to the supervisor.",
          "ব্যাচ বা মেয়াদ ভুল হলে রেকর্ডটি পর্যালোচনার জন্য আলাদা রাখুন ও ক্রয় নম্বর সুপারভাইজারকে জানান।"
        ]
      ]
    },
    {
      "role": "PHARMACIST",
      "screen": "pharmacist-pharmacy-returns",
      "t": [
        "Check a medicine return",
        "ওষুধ ফেরত যাচাই"
      ],
      "path": "Pharmacy → Returns",
      "rows": [
        [
          "Use the original sale or dispense record to identify an eligible return.",
          "ফেরতের যোগ্যতা দেখতে মূল বিক্রয় বা বিতরণ রেকর্ড ব্যবহার করুন।"
        ],
        [
          "Locate the source sale and compare the customer, medicine, batch and previously returned quantity.",
          "মূল বিক্রয় খুঁজে ক্রেতা, ওষুধ, ব্যাচ ও আগে ফেরত দেওয়া পরিমাণ মেলান।"
        ],
        [
          "Use the available return action, record the permitted quantity and reason, and verify the calculated amount before confirming.",
          "অনুমোদিত ফেরত অপশনে পরিমাণ ও কারণ লিখুন। নিশ্চিত করার আগে গণনা করা অর্থ দেখুন।"
        ],
        [
          "Find the new return number in Medicine Return List. Open Actions and check Return Details against the receipt.",
          "Medicine Return List-এ নতুন ফেরত নম্বর খুঁজুন। Actions থেকে Return Details খুলে রসিদ মেলান।"
        ],
        [
          "Confirm any financial refund and stock disposition separately with the responsible teams.",
          "আর্থিক ফেরত ও স্টকের পরবর্তী ব্যবস্থা সংশ্লিষ্ট দলের সঙ্গে আলাদাভাবে নিশ্চিত করুন।"
        ]
      ]
    },
    {
      "role": "INVENTORY_STAFF",
      "screen": "detail-inventory_staff-inventory",
      "t": [
        "Receive, issue and transfer stock",
        "স্টক গ্রহণ, বিতরণ ও স্থানান্তর"
      ],
      "path": "Inventory → Receive / Issue / Transfer",
      "rows": [
        [
          "Check the store on every movement. The same item can be held in several stores.",
          "প্রতি লেনদেনে স্টোর দেখুন। একই আইটেম একাধিক স্টোরে থাকতে পারে।"
        ],
        [
          "Under Receive select item, store and supplier. Enter the batch, quantity and cost from the delivery documents. Use Receive Stock.",
          "Receive-এ আইটেম, স্টোর ও সরবরাহকারী বাছুন। চালান দেখে ব্যাচ, পরিমাণ ও মূল্য লিখে Receive Stock চাপুন।"
        ],
        [
          "For an approved issue, check the source balance, destination department and quantity, then use Issue Stock.",
          "অনুমোদিত বিতরণে উৎসের মজুত, গন্তব্য বিভাগ ও পরিমাণ মিলিয়ে Issue Stock চাপুন।"
        ],
        [
          "For a transfer select different source and destination stores. Confirm the movement reference and both balances.",
          "স্থানান্তরে আলাদা উৎস ও গন্তব্য স্টোর বাছুন। লেনদেন নম্বর ও দুই মজুত দেখুন।"
        ],
        [
          "When a count differs, recount and request an authorized adjustment with a reason. Keep the original receipt.",
          "অমিল হলে আবার গুনুন ও কারণসহ অনুমোদিত সমন্বয় চান। মূল রসিদ রাখুন।"
        ]
      ]
    },
    {
      "role": "INVENTORY_STAFF",
      "screen": "inventory_staff-inventory-items",
      "t": [
        "Identify a stock item and request more",
        "স্টক আইটেম খুঁজুন ও চাহিদা দিন"
      ],
      "path": "Inventory → Items → Requisitions",
      "rows": [
        [
          "Use a consistent code and unit when requesting supplies.",
          "চাহিদা দেওয়ার সময় একই কোড ও একক ব্যবহার করুন।"
        ],
        [
          "Search by item name or code and compare category, unit and store. Check available stock and existing requests.",
          "নাম বা কোড দিয়ে খুঁজে বিভাগ, একক ও স্টোর দেখুন। মজুত ও আগের চাহিদা যাচাই করুন।"
        ],
        [
          "Open the requisition area. Select the requesting department, item, quantity and priority. Add the expected date if shown.",
          "চাহিদা অংশ খুলে বিভাগ, আইটেম, পরিমাণ ও অগ্রাধিকার দিন। চাওয়া হলে প্রয়োজনের তারিখ দিন।"
        ],
        [
          "Review the unit and submit once. Use the request reference to follow approval and fulfillment.",
          "একক দেখে একবার জমা দিন। অনুরোধ নম্বর দিয়ে অনুমোদন ও সরবরাহ অনুসরণ করুন।"
        ],
        [
          "For an unknown item ask the manager to check the catalog before adding another code.",
          "অপরিচিত আইটেমে নতুন কোড দেওয়ার আগে ব্যবস্থাপককে তালিকা দেখতে বলুন।"
        ]
      ]
    },
    {
      "role": "INVENTORY_MANAGER",
      "screen": "inventory_manager-inventory-requests",
      "t": [
        "Review supply requests",
        "সরবরাহের অনুরোধ পর্যালোচনা"
      ],
      "path": "Inventory → Requests",
      "rows": [
        [
          "Compare requested quantities with stock and pending replenishment.",
          "চাহিদার সঙ্গে মজুত ও আসন্ন সরবরাহ মেলান।"
        ],
        [
          "Review the item, department, store, supplier, quantity, priority and expected date in the request list.",
          "তালিকায় আইটেম, বিভাগ, স্টোর, সরবরাহকারী, পরিমাণ, অগ্রাধিকার ও তারিখ দেখুন।"
        ],
        [
          "Check for existing supply or a pending purchase. Use the permitted approval or purchasing step and record the decision.",
          "মজুত বা চলমান ক্রয় দেখুন। অনুমোদিত সিদ্ধান্ত বা ক্রয়ের ধাপ সম্পন্ন করে সিদ্ধান্ত লিখুন।"
        ],
        [
          "Follow the updated status. On arrival match the supplier reference to the receipt and ask the store to verify the quantity.",
          "হালনাগাদ অবস্থা দেখুন। পণ্য এলে চালান ও গ্রহণ রসিদ মিলিয়ে স্টোরকে পরিমাণ যাচাই করতে বলুন।"
        ],
        [
          "A requested quantity is still pending until received. Check the receiving store before marking work complete.",
          "গ্রহণ না হওয়া পর্যন্ত চাওয়া পরিমাণ বাকি। কাজ শেষ করার আগে গ্রহণকারী স্টোরে যাচাই করুন।"
        ]
      ]
    },
    {
      "role": "INVENTORY_MANAGER",
      "screen": "inventory_manager-inventory-reports",
      "t": [
        "Reconcile store balances",
        "স্টোরের হিসাব মেলান"
      ],
      "path": "Inventory → Reports",
      "rows": [
        [
          "Use the same date range, item and store for all comparisons.",
          "সব তুলনায় একই সময়সীমা, আইটেম ও স্টোর রাখুন।"
        ],
        [
          "Select the report and filters. Record the opening quantity, receipts, issues, transfers and adjustments.",
          "প্রতিবেদন ও ফিল্টার বাছুন। শুরুর মজুত, গ্রহণ, বিতরণ, স্থানান্তর ও সমন্বয় নিন।"
        ],
        [
          "Trace a difference to the batch and movement date. Compare the closing quantity with the physical count.",
          "অমিল হলে ব্যাচ ও লেনদেনের তারিখ দেখুন। শেষ মজুতের সঙ্গে প্রকৃত গণনা মেলান।"
        ],
        [
          "Review exceptions with the storekeeper and document the resolution. Refresh after an approved correction.",
          "স্টোর কর্মীর সঙ্গে অমিল দেখে সমাধান লিখুন। অনুমোদিত সংশোধনের পর রিফ্রেশ করুন।"
        ],
        [
          "A transfer affects two stores. Include both sides before treating it as a loss.",
          "স্থানান্তরে দুই স্টোর বদলায়। ঘাটতি ধরার আগে উভয় দিক দেখুন।"
        ]
      ]
    },
    {
      "role": "BLOOD_BANK_OFFICER",
      "screen": "blood_bank_officer-blood-bank-donors",
      "t": [
        "Register a donor and trace a unit",
        "দাতা নিবন্ধন ও ইউনিট অনুসরণ"
      ],
      "path": "Blood Bank → Donors",
      "rows": [
        [
          "Keep donor, donation and unit identifiers distinct throughout the process.",
          "দাতা, দান ও ইউনিটের নম্বর আলাদাভাবে সংরক্ষণ করুন।"
        ],
        [
          "Search the Donor Register by name or phone. Check donor ID, eligibility record and last donation.",
          "নাম বা ফোন দিয়ে Donor Register খুঁজুন। দাতা আইডি, যোগ্যতার রেকর্ড ও শেষ দান দেখুন।"
        ],
        [
          "For a new donor enter documented details, group, contact and remarks. Use Save Donor and verify the assigned ID.",
          "নতুন দাতার নথিভুক্ত পরিচয়, গ্রুপ, যোগাযোগ ও মন্তব্য দিয়ে Save Donor চাপুন। আইডি মেলান।"
        ],
        [
          "Record screening and collection under the correct donor. Match unit labels, recorded test status and component identifiers to the stock record.",
          "সঠিক দাতার স্ক্রিনিং ও সংগ্রহ লিখুন। ইউনিট লেবেল, পরীক্ষার অবস্থা ও উপাদানের নম্বর স্টকের সঙ্গে মেলান।"
        ],
        [
          "Hold any mismatched or quarantined unit for authorized review. Registration alone does not establish eligibility.",
          "অমিল বা কোয়ারেন্টিনে থাকা ইউনিট পর্যালোচনার জন্য রাখুন। নিবন্ধন করলেই যোগ্যতা নিশ্চিত হয় না।"
        ]
      ]
    },
    {
      "role": "BLOOD_BANK_OFFICER",
      "screen": "blood_bank_officer-blood-bank-crossmatch",
      "t": [
        "Record a crossmatch",
        "ক্রসম্যাচ নথিভুক্ত করুন"
      ],
      "path": "Blood Bank → Crossmatch",
      "rows": [
        [
          "Enter only the result supplied by the authorized testing team.",
          "শুধু অনুমোদিত পরীক্ষক দলের দেওয়া ফল লিখুন।"
        ],
        [
          "Select the correct request from Request Queue. Check patient identity, requested component, quantity and urgency.",
          "Request Queue থেকে অনুরোধ বেছে রোগী, উপাদান, পরিমাণ ও জরুরি অবস্থা দেখুন।"
        ],
        [
          "Match the unit number and documented patient group. Enter Compatibility and Result exactly as recorded.",
          "ইউনিট নম্বর ও নথিভুক্ত রোগীর গ্রুপ মেলান। নথি অনুযায়ী Compatibility ও Result লিখুন।"
        ],
        [
          "Recheck request and unit together, choose Record Crossmatch and verify the saved status.",
          "অনুরোধ ও ইউনিট আবার মিলিয়ে Record Crossmatch চাপুন। সংরক্ষিত অবস্থা দেখুন।"
        ],
        [
          "For a mismatch or blocked result stop and contact the authorized lead. Keep emergency override off in routine work.",
          "অমিল বা বাধা এলে থামুন ও দায়িত্বপ্রাপ্ত প্রধানকে জানান। নিয়মিত কাজে জরুরি ওভাররাইড বন্ধ রাখুন।"
        ]
      ]
    },
    {
      "role": "BLOOD_BANK_OFFICER",
      "screen": "blood_bank_officer-blood-bank-issue",
      "t": [
        "Record an authorized issue",
        "অনুমোদিত ইউনিট বিতরণ লিখুন"
      ],
      "path": "Blood Bank → Issue",
      "rows": [
        [
          "Use the approved request and released stock record together.",
          "অনুমোদিত অনুরোধ ও ছাড় পাওয়া স্টক রেকর্ড একসঙ্গে দেখুন।"
        ],
        [
          "Check the request number, patient, component and documented clearance. Match the physical unit to Safe unit.",
          "অনুরোধ নম্বর, রোগী, উপাদান ও নথিভুক্ত অনুমোদন দেখুন। হাতে থাকা ইউনিট Safe unit-এর সঙ্গে মেলান।"
        ],
        [
          "Record Received by, the receiving ward, OT or emergency department and the transport condition.",
          "Received by, গ্রহীতা ওয়ার্ড, ওটি বা জরুরি বিভাগ এবং পরিবহনের অবস্থা লিখুন।"
        ],
        [
          "After required checks choose Issue Blood once. Confirm the issue record and changed unit status with the receiver.",
          "নির্ধারিত যাচাই শেষে একবার Issue Blood চাপুন। গ্রহীতার সঙ্গে বিতরণ রেকর্ড ও ইউনিটের নতুন অবস্থা মেলান।"
        ],
        [
          "If the unit is unavailable, check stock, crossmatch and prior issues with the authorized officer before proceeding.",
          "ইউনিট না এলে কাজের আগে দায়িত্বপ্রাপ্ত কর্মকর্তার সঙ্গে স্টক, ক্রসম্যাচ ও আগের বিতরণ দেখুন।"
        ]
      ]
    },
    {
      "role": "OT_MANAGER",
      "screen": "form-ot_manager-ot-bookings",
      "t": [
        "Book a theatre case",
        "অপারেশনের বুকিং দিন"
      ],
      "path": "OT → Bookings → New Booking",
      "rows": [
        [
          "Check existing cases before creating a booking.",
          "নতুন বুকিংয়ের আগে চলমান কেস দেখুন।"
        ],
        [
          "Search for the patient and verify the ID and admission. Use the requested procedure and recorded diagnosis.",
          "রোগী খুঁজে আইডি ও ভর্তি মেলান। অনুরোধের পদ্ধতি ও নথিভুক্ত রোগনির্ণয় নিন।"
        ],
        [
          "Select Type and Priority. Enter preferred time, planned duration and department from the approved request.",
          "Type ও Priority বাছুন। অনুমোদিত অনুরোধ থেকে সময়, সম্ভাব্য সময়কাল ও বিভাগ দিন।"
        ],
        [
          "Choose Create Booking and locate the booking number and status in the list.",
          "Create Booking চাপুন। তালিকায় বুকিং নম্বর ও অবস্থা দেখুন।"
        ],
        [
          "A booking still needs a confirmed room and team. Review the calendar before giving a final time.",
          "বুকিংয়ের পর কক্ষ ও দল নিশ্চিত করতে হয়। চূড়ান্ত সময় দেওয়ার আগে ক্যালেন্ডার দেখুন।"
        ]
      ]
    },
    {
      "role": "OT_MANAGER",
      "screen": "ot_manager-ot-calendar",
      "t": [
        "Coordinate the theatre list",
        "ওটির সময়সূচি সমন্বয়"
      ],
      "path": "OT → Calendar → OT Case Sheet",
      "rows": [
        [
          "Use one booking reference for scheduling, preparation, procedure and recovery.",
          "সময়সূচি, প্রস্তুতি, অপারেশন ও রিকভারিতে একই বুকিং নম্বর ব্যবহার করুন।"
        ],
        [
          "Check Rooms and the calendar. Confirm room availability, assigned team, date, start time and duration.",
          "Rooms ও ক্যালেন্ডারে কক্ষ, দল, তারিখ, শুরুর সময় ও সময়কাল মেলান।"
        ],
        [
          "Review Pre-Op, Consumable, Equipment and Document entries. Check the anesthesia decision and unresolved risks.",
          "Pre-Op, Consumable, Equipment ও Document দেখুন। অ্যানেস্থেশিয়ার সিদ্ধান্ত ও অমীমাংসিত ঝুঁকি যাচাই করুন।"
        ],
        [
          "Record Ready, Start and Complete only at the corresponding approved milestones. Check the status and recovery handover after completion.",
          "অনুমোদিত পর্যায়ে যথাক্রমে Ready, Start ও Complete দিন। শেষে স্ট্যাটাস ও রিকভারি হস্তান্তর দেখুন।"
        ],
        [
          "For a conflict or cancellation confirm the decision, update the booking and notify the team. Avoid starting a duplicate case.",
          "সময় মিলে গেলে বা বাতিল হলে সিদ্ধান্ত যাচাই করে বুকিং বদলান ও দলকে জানান। একই কেস দুবার শুরু করবেন না।"
        ]
      ]
    },
    {
      "role": "SURGEON",
      "screen": "form-surgeon-ot-case-sheet",
      "t": [
        "Write the operative note",
        "অপারেশনের নোট লিখুন"
      ],
      "path": "OT → Case Sheet → Notes",
      "rows": [
        [
          "Confirm the booking number and patient before documenting the procedure.",
          "নোট লেখার আগে বুকিং নম্বর ও রোগী নিশ্চিত করুন।"
        ],
        [
          "Open the correct case. Review the planned procedure, preoperative checklist and recorded clearance.",
          "সঠিক কেস খুলে পরিকল্পিত পদ্ধতি, প্রস্তুতির তালিকা ও অনুমোদন দেখুন।"
        ],
        [
          "Choose Notes and enter the performed procedure, findings and surgeon notes. Reconcile the recorded instrument and sponge counts with the team.",
          "Notes খুলে সম্পাদিত পদ্ধতি, পর্যবেক্ষণ ও সার্জনের নোট লিখুন। দলের সঙ্গে যন্ত্র ও স্পঞ্জের সংখ্যা মেলান।"
        ],
        [
          "Select the actual Outcome, use Save Notes and check the case sheet before handing over.",
          "প্রকৃত Outcome বেছে Save Notes চাপুন। হস্তান্তরের আগে কেস শিট দেখুন।"
        ],
        [
          "Report unresolved counts or a wrong case through the theatre’s escalation process before signing off.",
          "গণনায় অমিল বা ভুল কেস হলে চূড়ান্ত করার আগে ওটির নিয়মে দায়িত্বপ্রাপ্ত ব্যক্তিকে জানান।"
        ]
      ]
    },
    {
      "role": "ANESTHETIST",
      "screen": "form-anesthetist-ot-anesthesia",
      "t": [
        "Document anesthesia status",
        "অ্যানেস্থেশিয়ার অবস্থা লিখুন"
      ],
      "path": "OT → Anesthesia → Case Sheet",
      "rows": [
        [
          "Record the responsible anesthetist’s assessment and decision for this booking.",
          "এই বুকিংয়ের দায়িত্বপ্রাপ্ত অ্যানেস্থেটিস্টের মূল্যায়ন ও সিদ্ধান্ত লিখুন।"
        ],
        [
          "Match the case number, patient, procedure and timing. Open Anesthesia.",
          "কেস নম্বর, রোগী, পদ্ধতি ও সময় মিলিয়ে Anesthesia খুলুন।"
        ],
        [
          "Select the documented Type, enter Assessment and Vitals and set the actual status to pending, cleared or hold.",
          "নথিভুক্ত Type বেছে Assessment ও Vitals লিখুন। সিদ্ধান্ত অনুযায়ী pending, cleared বা hold দিন।"
        ],
        [
          "Choose Save Anesthesia, reopen the case and communicate the displayed decision to the OT team.",
          "Save Anesthesia দিয়ে কেস আবার খুলুন। দেখানো সিদ্ধান্ত ওটি দলকে জানান।"
        ],
        [
          "If clearance changes, update the responsible team promptly and check the case sheet before any readiness change.",
          "সিদ্ধান্ত বদলালে দ্রুত দলকে জানান। প্রস্তুতির অবস্থা বদলানোর আগে কেস শিট দেখুন।"
        ]
      ]
    },
    {
      "role": "OT_NURSE",
      "screen": "form-ot_nurse-ot-checklist",
      "t": [
        "Complete the preoperative checklist",
        "অপারেশনের আগের তালিকা পূরণ"
      ],
      "path": "OT → Checklist → Pre-Op",
      "rows": [
        [
          "Record each check against its source. A tick represents a completed verification.",
          "উৎস দেখে প্রতিটি ঘর পূরণ করুন। টিক দেওয়া মানে যাচাই শেষ।"
        ],
        [
          "Verify the patient and procedure. Review consent and documented anesthesia, laboratory, imaging and blood requirements.",
          "রোগী ও পদ্ধতি মেলান। সম্মতি এবং অ্যানেস্থেশিয়া, ল্যাব, ইমেজিং ও রক্তের নথি দেখুন।"
        ],
        [
          "Record confirmed NPO, site, equipment and implant checks as applicable. Enter unresolved points in Risk Notes.",
          "প্রযোজ্য ক্ষেত্রে যাচাই করা NPO, স্থান, সরঞ্জাম ও ইমপ্লান্টের অবস্থা দিন। বাকি বিষয় Risk Notes-এ লিখুন।"
        ],
        [
          "Use Save Checklist and review Pre-Op Ready with the team. Mark readiness only after the authorized checks.",
          "Save Checklist চাপুন ও দলসহ Pre-Op Ready দেখুন। অনুমোদিত যাচাই শেষ হলেই প্রস্তুত দিন।"
        ],
        [
          "If any required check is missing, leave it unresolved and alert the theatre lead.",
          "আবশ্যিক যাচাই বাকি থাকলে তা অসম্পূর্ণ রেখে ওটি প্রধানকে জানান।"
        ]
      ]
    },
    {
      "role": "OT_NURSE",
      "screen": "ot_nurse-ot-recovery",
      "t": [
        "Record the recovery handover",
        "রিকভারি হস্তান্তর নথিভুক্ত করুন"
      ],
      "path": "OT → Recovery",
      "rows": [
        [
          "Use the completed procedure’s case sheet for the next handover.",
          "সম্পন্ন অপারেশনের কেস শিট দিয়ে পরবর্তী হস্তান্তর করুন।"
        ],
        [
          "Select the booking and review the outcome, notes and current recovery status.",
          "বুকিং বেছে ফলাফল, নোট ও রিকভারির বর্তমান অবস্থা দেখুন।"
        ],
        [
          "Open Recovery, record the observations and destination confirmed by the team and save the entry.",
          "Recovery খুলে দলের নিশ্চিত করা পর্যবেক্ষণ ও গন্তব্য লিখে সংরক্ষণ করুন।"
        ],
        [
          "Check the updated case summary. Give the receiving team the case reference and outstanding tasks.",
          "হালনাগাদ সারাংশ দেখুন। গ্রহীতা দলকে কেস নম্বর ও বাকি কাজ জানান।"
        ],
        [
          "If the destination or status differs from the handover record, reconcile it with both teams before closing.",
          "গন্তব্য বা অবস্থা হস্তান্তর নথির সঙ্গে না মিললে বন্ধ করার আগে উভয় দলের সঙ্গে মেলান।"
        ]
      ]
    },
    {
      "role": "OT_BILLING_OFFICER",
      "screen": "form-ot_billing_officer-ot-billing",
      "t": [
        "Send theatre charges to the cashier",
        "ওটির চার্জ ক্যাশিয়ারের কাছে পাঠান"
      ],
      "path": "OT → Billing → Case Sheet",
      "rows": [
        [
          "Post from the correct case so charges remain traceable to the booking.",
          "সঠিক কেস থেকে বিল দিন যাতে বুকিং অনুসরণ করা যায়।"
        ],
        [
          "Select the case and verify the booking, patient and procedure. Check whether a cashier invoice already exists.",
          "কেস বেছে বুকিং, রোগী ও পদ্ধতি মেলান। ক্যাশিয়ারের বিল আগে থেকেই আছে কি না দেখুন।"
        ],
        [
          "Open Billing. Compare the charge list and total against approved procedure and consumable records.",
          "Billing খুলে অনুমোদিত পদ্ধতি ও ব্যবহৃত সামগ্রীর সঙ্গে চার্জ ও মোট মেলান।"
        ],
        [
          "Use Post cashier invoice once. Confirm the invoice reference with the cashier for collection and A5 printing.",
          "একবার Post cashier invoice চাপুন। টাকা গ্রহণ ও এ৫ প্রিন্টের জন্য ক্যাশিয়ারকে বিল নম্বর দিন।"
        ],
        [
          "For a missing or duplicate charge, pass the booking and invoice numbers to billing for review before reposting.",
          "চার্জ বাদ গেলে বা দুবার এলে আবার জমা দেওয়ার আগে বিলিংকে বুকিং ও বিল নম্বর দিন।"
        ]
      ]
    },
    {
      "role": "HR_MANAGER",
      "screen": "hr_manager-hr-recruitment",
      "t": [
        "Open a vacancy and hire",
        "শূন্য পদ ও নিয়োগ"
      ],
      "path": "HR → Recruitment",
      "rows": [
        [
          "Keep the vacancy, candidate and employment records linked.",
          "শূন্য পদ, প্রার্থী ও কর্মী রেকর্ডের সংযোগ রাখুন।"
        ],
        [
          "Use Job Opening to record the approved position and department. Review existing openings first.",
          "আগের পদ দেখে Job Opening থেকে অনুমোদিত পদ ও বিভাগ লিখুন।"
        ],
        [
          "Open Candidate to record the application and interview outcome for the right vacancy.",
          "সঠিক পদের আবেদন ও সাক্ষাৎকারের ফল Candidate-এ লিখুন।"
        ],
        [
          "After selection use Hire and check the new employee in Employees. Reuse the generated record for onboarding.",
          "নির্বাচনের পর Hire চাপুন। Employees-এ নতুন কর্মী দেখে সেই রেকর্ডে যোগদানের কাজ শেষ করুন।"
        ],
        [
          "If a matching employee exists, verify the employee number with HR before converting the candidate again.",
          "কর্মী আগে থেকে থাকলে আবার নিয়োগের আগে এইচআরের সঙ্গে কর্মী নম্বর মেলান।"
        ]
      ]
    },
    {
      "role": "HR_MANAGER",
      "screen": "detail-hr_manager-hr-employees",
      "t": [
        "Create an employee record",
        "কর্মী রেকর্ড তৈরি"
      ],
      "path": "HR → Employees → Add Employee",
      "rows": [
        [
          "HR records and system access are managed separately.",
          "কর্মীর নথি ও সফটওয়্যারের অনুমতি আলাদাভাবে পরিচালিত হয়।"
        ],
        [
          "Search for an existing employee or converted hire. If new, open Add Employee and match identity and contact details.",
          "আগের কর্মী বা নিয়োগ রেকর্ড খুঁজুন। নতুন হলে Add Employee খুলে পরিচয় ও যোগাযোগ মেলান।"
        ],
        [
          "Select department, designation, employment type, joining date and status. Check any linked user carefully.",
          "বিভাগ, পদ, চাকরির ধরন, যোগদানের তারিখ ও অবস্থা বাছুন। সংযুক্ত ব্যবহারকারী যাচাই করুন।"
        ],
        [
          "Enter authorized license, expiry, contract and emergency details. Save Employee and confirm the assigned employee number.",
          "অনুমোদিত লাইসেন্স, মেয়াদ, চুক্তি ও জরুরি তথ্য দিয়ে Save Employee চাপুন। কর্মী নম্বর নিশ্চিত করুন।"
        ],
        [
          "Give Admin the employee number for access setup. Limit bank and personal data to authorized HR and payroll staff.",
          "অনুমতির জন্য অ্যাডমিনকে কর্মী নম্বর দিন। ব্যাংক ও ব্যক্তিগত তথ্য অনুমোদিত এইচআর ও বেতন কর্মীদের মধ্যে সীমিত রাখুন।"
        ]
      ]
    },
    {
      "role": "HR_MANAGER",
      "screen": "hr_manager-hr-roster",
      "t": [
        "Plan a shift and assign duty",
        "শিফট ও দায়িত্ব নির্ধারণ"
      ],
      "path": "HR → Roster",
      "rows": [
        [
          "Match the roster with approved leave and department coverage.",
          "অনুমোদিত ছুটি ও বিভাগের চাহিদার সঙ্গে রোস্টার মেলান।"
        ],
        [
          "Review existing shifts. Use Create Shift for a missing shift and check start and end times.",
          "আগের শিফট দেখুন। নতুন হলে Create Shift দিয়ে শুরু ও শেষের সময় মেলান।"
        ],
        [
          "Open Assign Duty and choose the employee, department, date and shift. Check leave and conflicting duties.",
          "Assign Duty খুলে কর্মী, বিভাগ, তারিখ ও শিফট বাছুন। ছুটি ও একই সময়ে অন্য দায়িত্ব আছে কি না দেখুন।"
        ],
        [
          "Save and check the employee’s entry on the intended date. Inform the responsible department about approved changes.",
          "সংরক্ষণ করে নির্ধারিত তারিখে কর্মীর এন্ট্রি দেখুন। অনুমোদিত পরিবর্তন বিভাগকে জানান।"
        ],
        [
          "For an overnight shift confirm both dates before correcting attendance.",
          "রাতের শিফটে হাজিরা সংশোধনের আগে উভয় তারিখ দেখুন।"
        ]
      ]
    },
    {
      "role": "HR_MANAGER",
      "screen": "hr_manager-hr-documents",
      "t": [
        "Track expiring documents",
        "নথির মেয়াদ অনুসরণ"
      ],
      "path": "HR → Documents",
      "rows": [
        [
          "Use Expiring and Expired to plan renewals.",
          "নবায়নের জন্য Expiring ও Expired দেখুন।"
        ],
        [
          "Choose Add Document and verify the employee and document type. Add the approved file or reference.",
          "Add Document বেছে কর্মী ও নথির ধরন মেলান। অনুমোদিত ফাইল বা রেফারেন্স দিন।"
        ],
        [
          "Check expiry against the source and add any renewal note. Save and confirm the row and status.",
          "মূল নথি দেখে মেয়াদ ও নবায়নের নোট লিখুন। সংরক্ষণ করে সারি ও অবস্থা দেখুন।"
        ],
        [
          "Review upcoming expiries and follow up with the employee. Verify new evidence before updating the record.",
          "যেসব নথির মেয়াদ শেষ হচ্ছে সেগুলোর জন্য কর্মীর সঙ্গে যোগাযোগ করুন। নতুন নথি যাচাই করে রেকর্ড বদলান।"
        ],
        [
          "Restrict access to personal documents and escalate missing mandatory records to the responsible manager.",
          "ব্যক্তিগত নথির প্রবেশাধিকার সীমিত রাখুন। আবশ্যিক নথি না থাকলে ব্যবস্থাপককে জানান।"
        ]
      ]
    },
    {
      "role": "HR_MANAGER",
      "screen": "hr_manager-hr-performance",
      "t": [
        "Record reviews, promotions and exits",
        "মূল্যায়ন, পদোন্নতি ও বিদায়"
      ],
      "path": "HR → Performance",
      "rows": [
        [
          "Check the signed decision and effective date before changing employment details.",
          "কর্মীর তথ্য বদলানোর আগে অনুমোদিত সিদ্ধান্ত ও কার্যকর তারিখ দেখুন।"
        ],
        [
          "For an Appraisal select the employee and period and record KPI, rating and feedback.",
          "Appraisal-এ কর্মী ও সময়কাল বেছে সূচক, রেটিং ও মতামত লিখুন।"
        ],
        [
          "Use Promotion only for an approved change. Confirm the designation, salary and effective period with payroll.",
          "অনুমোদিত পরিবর্তনেই Promotion নিন। পদ, বেতন ও কার্যকর সময় বেতন বিভাগের সঙ্গে মেলান।"
        ],
        [
          "For Exit record the resignation and clearance status. Confirm outstanding duties, payroll settlement and access closure with the relevant teams.",
          "Exit-এ পদত্যাগ ও ছাড়পত্রের অবস্থা দিন। বাকি দায়িত্ব, চূড়ান্ত পাওনা ও লগইন বন্ধ করা সংশ্লিষ্ট দলের সঙ্গে নিশ্চিত করুন।"
        ],
        [
          "Reopen the employee record and verify the new status. Investigate an incorrect payroll period before final approval.",
          "কর্মী রেকর্ড আবার খুলে নতুন অবস্থা দেখুন। বেতনের সময়কাল ভুল হলে অনুমোদনের আগে যাচাই করুন।"
        ]
      ]
    },
    {
      "role": "DEPARTMENT_HEAD",
      "screen": "department_head-hr-attendance",
      "t": [
        "Review daily attendance",
        "দৈনিক হাজিরা পর্যালোচনা"
      ],
      "path": "HR → Attendance",
      "rows": [
        [
          "Use the department roster for the date being reviewed.",
          "নির্দিষ্ট তারিখের বিভাগীয় রোস্টার ব্যবহার করুন।"
        ],
        [
          "Choose the date and department. Compare the employee list with assigned duty and approved leave.",
          "তারিখ ও বিভাগ বেছে দায়িত্ব ও অনুমোদিত ছুটির সঙ্গে তালিকা মেলান।"
        ],
        [
          "Use Mark Attendance where allowed. Record the verified status such as Present, Late, Absent, Half day or On leave.",
          "অনুমতি থাকলে Mark Attendance থেকে যাচাই করা Present, Late, Absent, Half day বা On leave দিন।"
        ],
        [
          "Save and review the totals and exceptions. Send documented corrections to HR before payroll is closed.",
          "সংরক্ষণ করে মোট ও অমিল দেখুন। বেতন চূড়ান্ত হওয়ার আগে প্রমাণসহ সংশোধন এইচআরকে দিন।"
        ],
        [
          "If an employee is missing, check the department, active status, roster and date before reporting absence.",
          "কর্মী না এলে অনুপস্থিত দেখানোর আগে বিভাগ, সক্রিয়তা, রোস্টার ও তারিখ দেখুন।"
        ]
      ]
    },
    {
      "role": "DEPARTMENT_HEAD",
      "screen": "department_head-hr-leave",
      "t": [
        "Review a leave request",
        "ছুটির আবেদন পর্যালোচনা"
      ],
      "path": "HR → Leave",
      "rows": [
        [
          "Review requests for your team according to the assigned approval stage.",
          "নিজের অনুমোদন ধাপ অনুযায়ী দলের আবেদন দেখুন।"
        ],
        [
          "Locate the employee and check leave type, dates, days, reason and current status.",
          "কর্মী খুঁজে ছুটির ধরন, তারিখ, দিন, কারণ ও বর্তমান অবস্থা দেখুন।"
        ],
        [
          "Compare the request with the duty roster and other approved absences. Confirm cover with the team.",
          "রোস্টার ও অন্য অনুমোদিত ছুটির সঙ্গে মেলান। বিকল্প দায়িত্ব নিশ্চিত করুন।"
        ],
        [
          "Use the available decision action and record the reason where requested. Refresh and check whether HR approval remains.",
          "অনুমোদিত সিদ্ধান্তের বোতাম ব্যবহার করে প্রয়োজনীয় কারণ লিখুন। রিফ্রেশ করে এইচআরের অনুমোদন বাকি কি না দেখুন।"
        ],
        [
          "If no decision action appears, verify the employee’s department and the current approval stage with HR.",
          "সিদ্ধান্তের বোতাম না এলে বিভাগ ও অনুমোদনের ধাপ এইচআরের সঙ্গে মেলান।"
        ]
      ]
    },
    {
      "role": "EMPLOYEE",
      "screen": "form-employee-hr-leave",
      "t": [
        "Request leave and check status",
        "ছুটি চান ও অবস্থা দেখুন"
      ],
      "path": "HR → Leave → Apply Leave",
      "rows": [
        [
          "Use your own employee profile and check your assigned duty before applying.",
          "নিজের প্রোফাইল ব্যবহার করুন ও আবেদনের আগে নিজের দায়িত্ব দেখুন।"
        ],
        [
          "Open Apply Leave. Check Employee and choose the correct leave type.",
          "Apply Leave খুলুন। Employee মিলিয়ে ছুটির ধরন বাছুন।"
        ],
        [
          "Enter Start, End, Days and a concise Reason. Review the requested dates and any overlap.",
          "Start, End, Days ও সংক্ষিপ্ত Reason লিখুন। তারিখ ও অন্য ছুটির সঙ্গে মিল আছে কি না দেখুন।"
        ],
        [
          "Choose Save Leave once. Find the entry and monitor Status until the required approvals are complete.",
          "একবার Save Leave চাপুন। তালিকায় আবেদন দেখে অনুমোদন শেষ হওয়া পর্যন্ত Status দেখুন।"
        ],
        [
          "A pending application still needs approval. If the dates are wrong, contact your department head with the request details.",
          "অপেক্ষমাণ আবেদনে অনুমোদন বাকি। তারিখ ভুল হলে আবেদনসহ বিভাগীয় প্রধানকে জানান।"
        ]
      ]
    },
    {
      "role": "PAYROLL_OFFICER",
      "screen": "form-payroll_officer-hr-payroll",
      "t": [
        "Generate a payroll preview",
        "বেতনের প্রিভিউ তৈরি"
      ],
      "path": "HR → Payroll → Run Payroll",
      "rows": [
        [
          "Start with a reviewed month and a single payroll run.",
          "যাচাই করা মাসের জন্য একটি বেতন প্রক্রিয়া শুরু করুন।"
        ],
        [
          "Check existing runs for the month. Reconcile employee status, approved attendance, leave and overtime with HR.",
          "মাসের আগের রান দেখুন। কর্মীর অবস্থা, হাজিরা, ছুটি ও ওভারটাইম এইচআরের সঙ্গে মেলান।"
        ],
        [
          "Choose Run Payroll, select Month, add the review Note and select Generate Preview.",
          "Run Payroll খুলে Month বাছুন, Note লিখে Generate Preview চাপুন।"
        ],
        [
          "Compare employee count, gross amounts, deductions, loan recoveries and net pay against the approved inputs.",
          "কর্মী সংখ্যা, মোট বেতন, কর্তন, ঋণ সমন্বয় ও নিট বেতন অনুমোদিত তথ্যের সঙ্গে মেলান।"
        ],
        [
          "A preview is for review. If totals differ, resolve the source data before submitting for approval.",
          "প্রিভিউ পর্যালোচনার জন্য। অমিল থাকলে অনুমোদনে পাঠানোর আগে উৎসের তথ্য ঠিক করুন।"
        ]
      ]
    },
    {
      "role": "PAYROLL_OFFICER",
      "screen": "payroll_officer-hr-payroll",
      "t": [
        "Review adjustments and payslips",
        "সমন্বয় ও বেতন স্লিপ যাচাই"
      ],
      "path": "HR → Payroll → Payslip Preview",
      "rows": [
        [
          "Select the correct run before applying a correction.",
          "সংশোধনের আগে সঠিক রান বাছুন।"
        ],
        [
          "Check Overtime review and Loans / Advances by employee. Match each deduction or addition with an approved record.",
          "কর্মী অনুযায়ী Overtime review ও Loans / Advances দেখুন। প্রতিটি যোগ বা কর্তন অনুমোদিত নথির সঙ্গে মেলান।"
        ],
        [
          "Record authorized arrears or corrections as adjustments with a reason. Recalculate the editable run and compare totals again.",
          "অনুমোদিত বকেয়া বা সংশোধন কারণসহ সমন্বয় করুন। সম্পাদনযোগ্য রানে পুনর্গণনা করে মোট মেলান।"
        ],
        [
          "Send the reviewed run for approval. After approval select the employee in Payslip Preview, verify the month and use Print privately.",
          "পর্যালোচিত রান অনুমোদনে দিন। অনুমোদনের পর Payslip Preview-তে কর্মী বেছে মাস দেখে গোপনে Print করুন।"
        ],
        [
          "For a locked period, refer the correction to the approver and retain the original payslip.",
          "সময়কাল লক থাকলে সংশোধন অনুমোদনকারীর কাছে পাঠান এবং মূল স্লিপ রাখুন।"
        ]
      ]
    },
    {
      "role": "ACCOUNTANT",
      "screen": "detail-accountant-accounting-vouchers",
      "t": [
        "Create a balanced voucher",
        "সুষম ভাউচার তৈরি"
      ],
      "path": "Accounting → Vouchers → New Voucher",
      "rows": [
        [
          "Use the source document and check for a previous posting first.",
          "মূল নথি নিয়ে আগের পোস্টিং আছে কি না দেখুন।"
        ],
        [
          "Choose Journal, Receipt, Payment, Contra, Adjustment or Opening balance. Check date and write a traceable narration.",
          "প্রযোজ্য Journal, Receipt, Payment, Contra, Adjustment বা Opening balance বাছুন। তারিখ ও শনাক্তযোগ্য বিবরণ লিখুন।"
        ],
        [
          "Select each account code and cost center. Enter debit and credit on the relevant lines. Use Add debit / credit line for more accounts.",
          "প্রতিটি হিসাব কোড ও খরচ কেন্দ্র বাছুন। সংশ্লিষ্ট সারিতে ডেবিট ও ক্রেডিট লিখুন। প্রয়োজনে Add debit / credit line চাপুন।"
        ],
        [
          "Check equal totals, choose Save Voucher and review the voucher reference. Post or forward for approval as permitted.",
          "দুই মোট সমান দেখে Save Voucher চাপুন ও নম্বর দেখুন। অনুমতি অনুযায়ী পোস্ট বা অনুমোদনে পাঠান।"
        ],
        [
          "For a posted error use the authorized reversal process and reference the original voucher. Preserve both entries.",
          "পোস্টিং ভুল হলে মূল ভাউচার নম্বরসহ অনুমোদিত বিপরীত এন্ট্রি দিন। উভয় এন্ট্রি রাখুন।"
        ]
      ]
    },
    {
      "role": "ACCOUNTANT",
      "screen": "accountant-accounting-ledger",
      "t": [
        "Trace a ledger balance",
        "খতিয়ানের ব্যালেন্স যাচাই"
      ],
      "path": "Accounting → Ledger",
      "rows": [
        [
          "Keep the same branch and period when comparing a ledger and its sources.",
          "খতিয়ান ও উৎস তুলনায় একই শাখা ও সময়কাল রাখুন।"
        ],
        [
          "Choose the account and date range. Check opening balance, debit, credit and closing balance.",
          "হিসাব ও তারিখ বাছুন। শুরুর ব্যালেন্স, ডেবিট, ক্রেডিট ও শেষ ব্যালেন্স দেখুন।"
        ],
        [
          "Locate a disputed amount by date and reference. Compare the journal and voucher with the receipt, payment or refund.",
          "তারিখ ও নম্বর দিয়ে অমিল খুঁজুন। রসিদ, পেমেন্ট বা ফেরতের সঙ্গে জার্নাল ও ভাউচার মেলান।"
        ],
        [
          "Check the posting status, reversal and cost center. Refresh after authorized corrections and keep the supporting references.",
          "পোস্টিং, বিপরীত এন্ট্রি ও খরচ কেন্দ্র দেখুন। অনুমোদিত সংশোধনের পর রিফ্রেশ করে প্রমাণ রাখুন।"
        ],
        [
          "When totals differ, check date boundaries and unposted entries before requesting an adjustment.",
          "মোট না মিললে সমন্বয় চাওয়ার আগে তারিখসীমা ও পোস্ট না হওয়া এন্ট্রি দেখুন।"
        ]
      ]
    },
    {
      "role": "ACCOUNTANT",
      "screen": "accountant-accounting-cash-closing",
      "t": [
        "Close and reconcile a cash day",
        "দৈনিক নগদ হিসাব বন্ধ করুন"
      ],
      "path": "Accounting → Cash Closing",
      "rows": [
        [
          "Reconcile each channel separately using acknowledged handovers and the day’s records.",
          "স্বীকৃত হস্তান্তর ও দিনের রেকর্ড দিয়ে প্রতিটি মাধ্যমের হিসাব আলাদা মেলান।"
        ],
        [
          "Choose the business date. Compare opening cash, receipts, refunds and payouts with the counted amount.",
          "ব্যবসার তারিখ বাছুন। শুরুর নগদ, প্রাপ্তি, ফেরত ও পরিশোধ গণনা করা অর্থের সঙ্গে মেলান।"
        ],
        [
          "Check bank, card and mobile receipts against their respective statements. Investigate each cash difference and document the reason.",
          "ব্যাংক, কার্ড ও মোবাইল প্রাপ্তি নিজ নিজ বিবরণীর সঙ্গে মেলান। নগদ অমিলের কারণ খুঁজে লিখুন।"
        ],
        [
          "Submit the closing for review. An authorized reviewer checks the reference, difference and evidence before Approve.",
          "সমাপনী পর্যালোচনায় দিন। অনুমোদিত ব্যক্তি নম্বর, অমিল ও প্রমাণ দেখে Approve করবেন।"
        ],
        [
          "Pending means review is outstanding. Confirm the final status and retain the closing reference for the next day.",
          "Pending মানে পর্যালোচনা বাকি। শেষ অবস্থা দেখে পরদিনের জন্য সমাপনী নম্বর রাখুন।"
        ]
      ]
    },
    {
      "role": "MANAGEMENT",
      "screen": "management-dashboard",
      "t": [
        "Read the operating dashboard",
        "ড্যাশবোর্ডে কার্যক্রম দেখুন"
      ],
      "path": "Dashboard",
      "rows": [
        [
          "Compare activity counts and amounts in the same reporting period.",
          "একই সময়ের কার্যক্রমের সংখ্যা ও অর্থ তুলনা করুন।"
        ],
        [
          "Check the active branch and date range. Refresh before the review meeting.",
          "সক্রিয় শাখা ও তারিখ দেখুন। সভার আগে রিফ্রেশ করুন।"
        ],
        [
          "Review outpatient volume, active admissions, collections and outstanding balances where visible. Distinguish daily activity from current totals.",
          "দৃশ্যমান বহির্বিভাগ, সক্রিয় ভর্তি, আদায় ও বকেয়া দেখুন। দিনের কার্যক্রম ও বর্তমান মোট আলাদা রাখুন।"
        ],
        [
          "Open the relevant report for an unexpected value. Record the filter and reference before asking a department to investigate.",
          "অস্বাভাবিক মানে সংশ্লিষ্ট প্রতিবেদন খুলুন। বিভাগকে জানানোর আগে ফিল্টার ও রেফারেন্স লিখে রাখুন।"
        ],
        [
          "A missing card can reflect permissions or subscription settings. Confirm access before treating it as zero.",
          "অনুমতি বা সাবস্ক্রিপশনে কার্ড লুকানো থাকতে পারে। শূন্য ধরার আগে অনুমতি দেখুন।"
        ]
      ]
    },
    {
      "role": "MANAGEMENT",
      "screen": "management-reporting",
      "t": [
        "Run, print and export a report",
        "প্রতিবেদন তৈরি, প্রিন্ট ও এক্সপোর্ট"
      ],
      "path": "Reports → Report Library",
      "rows": [
        [
          "Select a report whose definition matches the question being reviewed.",
          "যে তথ্য দরকার তার সংজ্ঞার সঙ্গে মেলে এমন প্রতিবেদন নিন।"
        ],
        [
          "Set From and To and choose the report category. Select the relevant report and refresh the data.",
          "From ও To দিয়ে বিভাগ এবং প্রতিবেদন বেছে তথ্য রিফ্রেশ করুন।"
        ],
        [
          "Use Run Report. Check the date range, chart, rows and totals. Compare revenue after discounts with actual receipts separately.",
          "Run Report চাপুন। তারিখ, চার্ট, সারি ও মোট দেখুন। ছাড়ের পরের আয় ও প্রকৃত আদায় আলাদা তুলনা করুন।"
        ],
        [
          "Use Print or Export CSV for authorized recipients. Open the export to check columns and period before sharing.",
          "অনুমোদিত প্রাপকের জন্য Print বা Export CSV নিন। শেয়ারের আগে ফাইল খুলে কলাম ও সময়কাল দেখুন।"
        ],
        [
          "For inconsistent totals, align branch, posting status and date range with the source desk. Keep identifiable exports private.",
          "মোট না মিললে উৎস ডেস্কের শাখা, পোস্টিং ও তারিখ মেলান। ব্যক্তিগত তথ্যসহ ফাইল গোপন রাখুন।"
        ]
      ]
    },
    {
      "role": "DIETITIAN",
      "screen": "detail-dietitian-catering-diet-orders",
      "t": [
        "Enter a patient diet order",
        "রোগীর খাবারের অর্ডার দিন"
      ],
      "path": "Catering → Patient Diet Orders",
      "rows": [
        [
          "Use the approved diet instruction for the current admission.",
          "বর্তমান ভর্তির অনুমোদিত খাদ্য নির্দেশনা ব্যবহার করুন।"
        ],
        [
          "Open a new diet order, find the patient and verify the admission or visit, ward and bed.",
          "নতুন অর্ডার খুলে রোগী খুঁজুন। ভর্তি বা ভিজিট, ওয়ার্ড ও বেড মেলান।"
        ],
        [
          "Choose the prescribed diet type and meal plan. Set start and end dates and enter documented allergies, restrictions and instructions.",
          "নির্ধারিত খাবারের ধরন ও পরিকল্পনা বাছুন। শুরু ও শেষের তারিখ, অ্যালার্জি, নিষেধ ও নির্দেশ লিখুন।"
        ],
        [
          "Review nutrition notes and use Save diet order. Check the active period and approval status before kitchen handover.",
          "পুষ্টি নোট দেখে Save diet order চাপুন। রান্নাঘরে পাঠানোর আগে কার্যকাল ও অনুমোদন দেখুন।"
        ],
        [
          "For conflicting instructions or a ward change, verify the order with the care team before meal generation.",
          "নির্দেশে অমিল বা ওয়ার্ড বদল হলে খাবারের তালিকা তৈরির আগে সেবাদলের সঙ্গে অর্ডার মেলান।"
        ]
      ]
    },
    {
      "role": "KITCHEN_STAFF",
      "screen": "kitchen_staff-catering-kitchen",
      "t": [
        "Prepare and deliver meal tickets",
        "খাবারের টিকিট তৈরি ও বিতরণ"
      ],
      "path": "Catering → Kitchen Queue → Delivery",
      "rows": [
        [
          "Use the approved active diets for the selected meal date.",
          "নির্বাচিত দিনের অনুমোদিত সক্রিয় খাদ্যতালিকা ব্যবহার করুন।"
        ],
        [
          "Set the date and meal filters. Review existing tickets before choosing Generate meals.",
          "তারিখ ও খাবার বাছুন। Generate meals চাপার আগে আগের টিকিট দেখুন।"
        ],
        [
          "Match the ticket with ward, bed, diet, restrictions and allergy information. Record preparation and required safety checks.",
          "টিকিটের ওয়ার্ড, বেড, খাবার, নিষেধ ও অ্যালার্জি মেলান। প্রস্তুতি ও নির্ধারিত নিরাপত্তা যাচাই লিখুন।"
        ],
        [
          "Open Delivery and confirm the recipient and destination. Update the ticket after the actual handover.",
          "Delivery খুলে গ্রহীতা ও গন্তব্য নিশ্চিত করুন। হস্তান্তরের পর টিকিট হালনাগাদ করুন।"
        ],
        [
          "If no ticket appears, check filters, approval, dates and holds with the dietitian before preparing a meal.",
          "টিকিট না এলে খাবার তৈরির আগে পুষ্টিবিদের সঙ্গে ফিল্টার, অনুমোদন, তারিখ ও স্থগিতাদেশ দেখুন।"
        ]
      ]
    },
    {
      "role": "CATERING_MANAGER",
      "screen": "catering_manager-catering-schedule",
      "t": [
        "Set meal times and diet plans",
        "খাবারের সময় ও পরিকল্পনা নির্ধারণ"
      ],
      "path": "Catering → Schedule",
      "rows": [
        [
          "Review the service schedule before generating daily meal tickets.",
          "প্রতিদিনের টিকিট তৈরির আগে সেবার সময়সূচি দেখুন।"
        ],
        [
          "Check existing meal times. Add or update an approved service window and verify its start and end.",
          "আগের সময় দেখে অনুমোদিত সময়সূচি যোগ বা বদলান। শুরু ও শেষ মেলান।"
        ],
        [
          "Use Add plan for the meal plan and Add diet for a diet type. Confirm approval requirements and active status.",
          "পরিকল্পনার জন্য Add plan এবং খাবারের ধরনের জন্য Add diet নিন। অনুমোদন ও সক্রিয়তা দেখুন।"
        ],
        [
          "Review the kitchen queue and Reports against expected totals. Use Inventory/Requisition for supply needs.",
          "প্রত্যাশিত সংখ্যার সঙ্গে রান্নাঘরের কিউ ও Reports মেলান। সরবরাহের জন্য Inventory/Requisition নিন।"
        ],
        [
          "Check affected active orders with the dietitian before changing a plan used by patients.",
          "চলমান পরিকল্পনা বদলানোর আগে পুষ্টিবিদের সঙ্গে সংশ্লিষ্ট অর্ডার দেখুন।"
        ]
      ]
    },
    {
      "role": "CATERING_MANAGER",
      "screen": "form-catering_manager-catering-staff-meals",
      "t": [
        "Record a staff meal",
        "কর্মীর খাবার নথিভুক্ত করুন"
      ],
      "path": "Catering → Staff Meals",
      "rows": [
        [
          "Link a meal to the correct employee and payment eligibility.",
          "সঠিক কর্মী ও অর্থ প্রদানের নিয়মের সঙ্গে খাবার যুক্ত করুন।"
        ],
        [
          "Choose Staff meal and find the employee by name or number. Check date and meal against existing entries.",
          "Staff meal বেছে নাম বা নম্বর দিয়ে কর্মী খুঁজুন। আগের এন্ট্রির সঙ্গে তারিখ ও খাবার মেলান।"
        ],
        [
          "Select paid, duty_free or complimentary according to approval. Enter the amount and any remarks.",
          "অনুমোদন অনুযায়ী paid, duty_free বা complimentary বাছুন। মূল্য ও মন্তব্য লিখুন।"
        ],
        [
          "Use payroll deduction only when authorized. Select Save staff meal and check the saved record and service status.",
          "অনুমোদন থাকলেই বেতন থেকে কর্তন নিন। Save staff meal দিয়ে রেকর্ড ও বিতরণ অবস্থা দেখুন।"
        ],
        [
          "Reconcile served meals with payroll deductions to prevent charging the same meal twice.",
          "দুবার চার্জ এড়াতে বিতরণ করা খাবারের সঙ্গে বেতন কর্তন মেলান।"
        ]
      ]
    },
    {
      "role": "TRANSPORT_MANAGER",
      "screen": "detail-transport_manager-transport-requests",
      "t": [
        "Register a transport request",
        "পরিবহনের অনুরোধ নিন"
      ],
      "path": "Transport → Requests → New Request",
      "rows": [
        [
          "Use the approved request details and the appropriate priority.",
          "অনুমোদিত অনুরোধ ও যথাযথ অগ্রাধিকার ব্যবহার করুন।"
        ],
        [
          "Check existing requests. Open New Request or the designated emergency option, then verify the passenger and service type.",
          "আগের অনুরোধ দেখুন। New Request বা জরুরি অপশন খুলে যাত্রী ও সেবা মেলান।"
        ],
        [
          "Record pickup, destination, requested time, priority and required vehicle type. Add the authorized travel notes.",
          "শুরুর স্থান, গন্তব্য, সময়, অগ্রাধিকার ও গাড়ির ধরন লিখুন। অনুমোদিত ভ্রমণ নোট দিন।"
        ],
        [
          "Check attendant requirements and Billable transport. Select Save and send the request number for approval and dispatch.",
          "সহায়তাকারীর প্রয়োজন ও Billable transport দেখুন। Save দিয়ে অনুমোদন ও গাড়ি পাঠানোর জন্য নম্বর দিন।"
        ],
        [
          "A saved request still needs a vehicle and driver assignment. Confirm dispatch before promising a pickup time.",
          "সংরক্ষিত অনুরোধে গাড়ি ও চালক বরাদ্দ বাকি। সময় দেওয়ার আগে গাড়ি পাঠানো নিশ্চিত করুন।"
        ]
      ]
    },
    {
      "role": "TRANSPORT_MANAGER",
      "screen": "form-transport_manager-transport-vehicles",
      "t": [
        "Maintain vehicle availability",
        "গাড়ির প্রাপ্যতা হালনাগাদ"
      ],
      "path": "Transport → Vehicles",
      "rows": [
        [
          "Keep the fleet register current before assigning trips.",
          "ট্রিপ বরাদ্দের আগে গাড়ির তালিকা হালনাগাদ রাখুন।"
        ],
        [
          "Find the vehicle registration. Check the vehicle type, capacity, assigned driver and fuel type.",
          "নিবন্ধন নম্বর খুঁজে গাড়ির ধরন, ধারণক্ষমতা, চালক ও জ্বালানি দেখুন।"
        ],
        [
          "Record verified equipment and the actual vehicle status. Save and confirm the fleet entry.",
          "যাচাই করা সরঞ্জাম ও গাড়ির প্রকৃত অবস্থা লিখুন। Save দিয়ে তালিকায় দেখুন।"
        ],
        [
          "Review maintenance, cleaning and schedule information before returning a vehicle to Available.",
          "Available দেওয়ার আগে রক্ষণাবেক্ষণ, পরিষ্কার ও সময়সূচি দেখুন।"
        ],
        [
          "If equipment or service status is uncertain, confirm with the responsible team before making the vehicle available.",
          "সরঞ্জাম বা সেবার অবস্থা অনিশ্চিত হলে বরাদ্দের আগে সংশ্লিষ্ট দলের সঙ্গে যাচাই করুন।"
        ]
      ]
    },
    {
      "role": "TRANSPORT_MANAGER",
      "screen": "transport_manager-transport-dispatch",
      "t": [
        "Assign and track a trip",
        "ট্রিপ বরাদ্দ ও অনুসরণ"
      ],
      "path": "Transport → Dispatch",
      "rows": [
        [
          "Use the approved request and check both driver and vehicle availability.",
          "অনুমোদিত অনুরোধ নিয়ে চালক ও গাড়ির প্রাপ্যতা দেখুন।"
        ],
        [
          "Set the date and filters. Confirm request status, route, time, vehicle requirements and accompanying staff.",
          "তারিখ ও ফিল্টার বেছে অনুরোধের অবস্থা, রুট, সময়, গাড়ির চাহিদা ও সহযাত্রী কর্মী দেখুন।"
        ],
        [
          "Assign an available vehicle and driver without a schedule conflict. Confirm dispatch and share the trip reference with the driver.",
          "অন্য ট্রিপের সময়ের সঙ্গে সংঘর্ষ এড়িয়ে খালি গাড়ি ও চালক বরাদ্দ করুন। গাড়ি পাঠানো নিশ্চিত করে চালককে ট্রিপ নম্বর দিন।"
        ],
        [
          "Follow pickup, transit and completion in Active & Recent Trips. Check any billable reference and vehicle status on return.",
          "Active & Recent Trips-এ যাত্রী তোলা, যাত্রা ও সমাপ্তি দেখুন। ফেরার পর বিলের রেফারেন্স ও গাড়ির অবস্থা মেলান।"
        ],
        [
          "If the trip is missing, broaden filters and check approval before creating another dispatch.",
          "ট্রিপ না এলে আবার বরাদ্দের আগে ফিল্টার কমিয়ে অনুমোদন দেখুন।"
        ]
      ]
    },
    {
      "role": "TRANSPORT_DRIVER",
      "screen": "transport_driver-transport-trips",
      "t": [
        "Update an assigned trip",
        "বরাদ্দ ট্রিপ হালনাগাদ"
      ],
      "path": "Transport → Trips → Active & Recent Trips",
      "rows": [
        [
          "Update trip events only when safely stopped.",
          "নিরাপদে গাড়ি থামিয়ে ট্রিপের তথ্য হালনাগাদ করুন।"
        ],
        [
          "Check the date, trip number, vehicle, route, pickup time and assigned driver. Confirm any discrepancy with dispatch.",
          "তারিখ, ট্রিপ নম্বর, গাড়ি, রুট, সময় ও নির্ধারিত চালক দেখুন। অমিল হলে ডিসপ্যাচকে জানান।"
        ],
        [
          "Use the row actions for pickup and transit at the actual stages. Confirm the passenger and destination according to the trip record.",
          "প্রকৃত সময়ে সারির অপশন থেকে যাত্রী তোলা ও যাত্রার অবস্থা দিন। রেকর্ড অনুযায়ী যাত্রী ও গন্তব্য মেলান।"
        ],
        [
          "After handover record completion and any required time or distance. Check the completed status and report vehicle issues.",
          "হস্তান্তরের পর সমাপ্তি ও প্রয়োজনীয় সময় বা দূরত্ব লিখুন। শেষ অবস্থা দেখে গাড়ির সমস্যা জানান।"
        ],
        [
          "For a changed route or unavailable trip, contact dispatch with the trip number before making changes.",
          "রুট বদল বা ট্রিপ না এলে পরিবর্তনের আগে ট্রিপ নম্বরসহ ডিসপ্যাচে যোগাযোগ করুন।"
        ]
      ]
    }
  ]
};
