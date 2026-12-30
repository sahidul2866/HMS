# Save On catalogue import

`saveon-catalog.enc` contains 2,578 service codes and 6,349 valid referrals from the December 2026 import. It includes 1,808 diagnostic tests with Normal, Urgent and STAT prices. The 770 other charges have no diagnostic priority. A missing report duration requires confirmation with the department. Patient files, transactions, staff credentials and account settings are excluded.

The repository is public. Keep the separate 32-byte key in a private location and store a secure backup of the key. Do not put it in a commit, image, command argument, build log or issue. The importer takes a file path. It authenticates the bundle with AES-256-GCM before reading any records. The application starts without the key.

## Import on another installation

1. Install the backend dependencies and select the intended database in the normal HMS configuration. Back it up. Run migrations through `20261229_0088` or later and provision the hospital branch.
2. From the `backend` directory, preview the import. For a local HQ installation on Windows, use the following command with the private key file.

```powershell
python -m app.scripts.import_saveon_catalog --database hms --branch HQ --key-file "$HOME\.hms\saveon-20261229\saveon-catalog.key"
```

3. Review the counts. Run the same command with `--apply` to insert the new records in one transaction. Existing service, investigation and referral codes are skipped. This preserves manual edits. Older entries with other codes will remain, including any earlier photo catalogue. Review those entries before billing.
4. Run the preview again to verify that it finds no new records. Open a new invoice and check a test under **Items → Priority**. Report estimates start when the bill is posted.

For an installation provisioned with the Save On hospital ID, use the configured database name and the branch code `SAVEON-MIRPUR10`. Make the key file available to the authorized operator only for the import. A push, deployment or application restart does not run the import.

## বাংলায় সংক্ষিপ্ত নির্দেশনা

অন্য কম্পিউটারে ডেটা নিতে অনুমোদিত অ্যাডমিনকে আলাদাভাবে চাবির ফাইলটি দিন। ডেটাবেসের ব্যাকআপ নিয়ে মাইগ্রেশন শেষ করুন। উপরের কমান্ডে আগে নতুন ও আগে থেকে থাকা রেকর্ডের সংখ্যা দেখুন। সঠিক ডেটাবেস ও শাখা নিশ্চিত করে একই কমান্ডের শেষে `--apply` দিন। আগে থেকে থাকা কোডের মূল্য বা তথ্য বদলাবে না। আবার প্রিভিউ চালালে নতুন রেকর্ডের সংখ্যা শূন্য দেখাবে। GitHub-এ চাবি আপলোড করবেন না।
