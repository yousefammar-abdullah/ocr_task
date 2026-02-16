import json
import jiwer
import glob
import os

def get_latest_ocr_file():
    """Get the most recent OCR output file."""
    ocr_files = glob.glob("tests/*_ocr_*.txt")
    if not ocr_files:
        raise FileNotFoundError("No OCR output files found")
    
    # Sort by modification time, get the latest
    latest_file = max(ocr_files, key=os.path.getmtime)
    return latest_file

gt = """كشف محمد اليوبي، مدير مديرية علم الأوبئة ومحاربة الأمراض بوزارة الصحة، أن 114 حالة مؤكدة بفيروس كورونا خلال 24 ساعة الماضية سجلت في بؤر عائلية ووحدات تجارية وصناعية.

وأعلنت وزارة الصحة، مساء اليوم، تسجيل 136 إصابة مؤكدة جديدة بفيروس كورونا المستجد خلال 24 ساعة الماضية، ليرتفع العدد الإجمالي للمصابين بالفيروس في المغرب إلى 2024 حالة.

وأوضح اليوبي، في التصريح الصحافي اليومي، أن "114 حالة من أصل 136 المسجلة تم اكتشافها في محيط حالات أخرى، وبالخصوص بؤر ظهرت في بعض الوحدات التجارية والصناعية وفي وسط عائلي لدى بعض الحالات".

وأضاف المسؤول ذاته أنه، إلى حدود اليوم، تتبع 12191 مخالطا ضمنهم 5338 مازالوا إلى الآن تحت المراقبة الصحية، بينما تم تسجيل 879 حالة مؤكدة في صفوف هؤلاء المخالطين من أصل 2024 حالة المسجلة بالمملكة.

وبخصوص المختبرات المرجعية للتحليلات الطبية، أورد مدير مديرية علم الأوبئة ومحاربة الأمراض بوزارة الصحة أنه، بالإضافة إلى مختبر باستور بالدار البيضاء ومختبر الفيروسات بالمعهد الوطني للصحة بالرباط ومختبرات المستشفيات العسكرية تمت إضافة ستة مختبرات تابعة للمستشفيات الجامعية بالإضافة إلى مختبرين تابعين لمؤسسات صحية شبه خاصة.

وأشار اليوبي، في تصريحه، إلى أن رفع عدد المختبرات المرجعية من شأنه أن يقلص المدة الزمنية على مستوى ظهور نتائج التحليلات المخبرية تجرى يوميا.

ووفق المعطيات الصادرة عن وزارة الصحة، فقد أجرى المغرب، اليوم الأربعاء، 730 تحليلة طبية بمجموع التراب الوطني، بينما بلغت الحالات المستبعدة، بعد تحاليل مخبرية سلبية، 8626 حالة منذ بداية انتشار الفيروس بالبلاد، وإلى حدود الساعة السادسة من مساء اليوم.

وأوضح مدير مديرية علم الأوبئة ومحاربة الأمراض بوزارة الصحة، في تصريح صحافي، أنه تم تسجيل حالتي وفاة جديدتين ليرتفع الععد الإجمالي للوفيات إلى 127 حالة إلى حدود مساء اليوم، فيما تم تسجيل 12 حالة شفاء جديدة، ليرتفع الإجمالي للحالات التي تماثلت للشفاء إلى 229 حالة."""

# Get the latest OCR file
ocr_file_path = get_latest_ocr_file()
print(f"Using OCR file: {ocr_file_path}")

with open(ocr_file_path, "r", encoding="utf-8") as f:
    ocr = f.read().strip()

print("Ground Truth (first 200 chars):")
print(gt[:200] + "...")
print("\nOCR Result (first 200 chars):")
print(ocr[:200] + "...")
print("\n" + "="*50 + "\n")

wer = jiwer.wer(gt, ocr)
cer = jiwer.cer(gt, ocr)

print("WER:", wer)
print("CER:", cer)

mer = jiwer.mer(gt, ocr)
wil = jiwer.wil(gt, ocr)
wip = jiwer.wip(gt, ocr)

print("\nAdditional metrics:")
print("MER (Match Error Rate):", mer)
print("WIL (Word Information Lost):", wil)
print("WIP (Word Information Preserved):", wip)

evaluation_results = {
    "ground_truth_length": len(gt),
    "ocr_length": len(ocr),
    "wer": wer,
    "cer": cer,
    "mer": mer,
    "wil": wil,
    "wip": wip,
    "ground_truth_sample": gt[:500],
    "ocr_sample": ocr[:500]
}

with open("evaluation_results.json", "w", encoding="utf-8") as f:
    json.dump(evaluation_results, f, ensure_ascii=False, indent=2)

print("\nEvaluation results saved to evaluation_results.json")
