"""Shipped Field Help texts (PRD Part 4 §4.4, Part 12 §8.2, Part 19). Pure data.

Keys are the field keys of `domain/fields.py`; every one needs English and Urdu (`missing`, checked by
`tools/check_help_text.py`). A new field needs its text here: by name, or by full key where the name means something
else on that screen. The Urdu of the Quality Master and glossary texts was typed in from the PDF page images; all
other Urdu was written for this app. A translator must review all of it before release.
The Owner's edits are stored separately (`services/field_help_service.py`), so "Reset to default" restores these.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from stockflow.domain.fields import FIELDS


@dataclass(frozen=True)
class HelpText:
    english: str = ""
    urdu: str = ""
    example: str = ""
    formula: str = ""  # calculated fields: the formula in words; never editable
    used_in: str = ""
    type: str = ""  # Input, Calc, Dropdown ...; "" = not stated by the PRD


_QUALITY = {  # Part 12 §8.2; PPI is the pop-up example of Part 4 §4.4
    "quality_name": HelpText(
        "Full recipe in the market format", "کپڑے کی ترکیب، مارکیٹ کے انداز میں",
        '30×30 / 76×68 / 63"', type="Calc (editable)",
    ),
    "tana_count": HelpText(
        "Thickness of the warp yarn. Higher count = finer, thinner yarn",
        "تانے کے دھاگے کی موٹائی۔ کاؤنٹ جتنا زیادہ، دھاگہ اتنا باریک", "30", type="Input",
    ),
    "tana_yarn_type": HelpText("Material of the warp yarn", "تانے کے دھاگے کی قسم", "Cotton", type="Dropdown"),
    "bana_count": HelpText("Thickness of the weft yarn", "بانے کے دھاگے کی موٹائی", "30", type="Input"),
    "bana_yarn_type": HelpText("Material of the weft yarn", "بانے کے دھاگے کی قسم", "Cotton", type="Dropdown"),
    "epi": HelpText(
        "Number of tana threads side by side in one inch of cloth width",
        "کپڑے کی چوڑائی کے ایک انچ میں تانے کے کتنے دھاگے ہیں", "76", type="Input",
    ),
    "ppi": HelpText(
        "How many bana (weft) threads are packed into one inch of cloth along its length. More picks = heavier, "
        "closer cloth, and the loom takes longer to weave a meter.",
        "کپڑے کی لمبائی میں ایک انچ کے اندر بانا کے کتنے دھاگے (پک) بُنے گئے ہیں۔ زیادہ پک کا مطلب ہے بھاری اور "
        "گھنا کپڑا، اور ایک میٹر بُننے میں زیادہ وقت۔",
        "68", used_in="picks for pay, meters from counter, bana per meter", type="Input",
    ),
    "width_in": HelpText(
        "Width of the finished grey cloth, in inches", "تیار کورے کپڑے کا پنا (چوڑائی) انچ میں", "63", type="Input",
    ),
    "weave": HelpText(
        "Pattern in which tana and bana cross", "بُنائی کا انداز، جس طرح تانا اور بانا ایک دوسرے کو کراس کرتے ہیں",
        "Plain", type="Dropdown",
    ),
    "tana_crimp_pct": HelpText(
        "Extra tana length used because threads go up and down in weaving; beam length is longer than cloth length",
        "بُنائی میں دھاگہ اوپر نیچے ہونے کی وجہ سے تانے کی اضافی لمبائی۔ بیم کی لمبائی کپڑے سے زیادہ ہوتی ہے",
        "8% → 1,080 m beam = 1,000 m cloth", type="Default",
    ),
    "bana_crimp_pct": HelpText(
        "Extra bana length; cloth on the loom (reed width) is wider than finished cloth",
        "بانے کی اضافی لمبائی۔ لوم پر کپڑا تیار کپڑے سے زیادہ چوڑا ہوتا ہے", "5%", type="Default",
    ),
    "wastage_pct": HelpText(
        "Normal yarn loss in sizing and weaving", "سائزنگ اور بُنائی میں دھاگے کا عام ضیاع", "3%", type="Default",
    ),
    "quality_code": HelpText(
        "Short code for this cloth recipe",
        "کپڑے کی اس قسم کا مختصر کوڈ",
        "Q-01", type="Auto-no.",
    ),
    "reed_count": HelpText(
        "Number of dents (gaps) per inch in the reed (the comb on the loom that spaces the tana)",
        "ریڈ (کنگھی) کے ایک انچ میں کتنے خانے (ڈینٹ) ہیں",
        "38", type="Input",
    ),
    "ends_per_dent": HelpText(
        "Tana threads passed through each dent",
        "ہر خانے میں تانے کے کتنے دھاگے ڈالے گئے ہیں",
        "2", type="Input",
    ),
    "selvedge_ends": HelpText(
        "Extra tana threads at both edges (kinara) to make strong edges",
        "دونوں کناروں (کنی) پر مضبوطی کے لیے اضافی دھاگے",
        "48", type="Input",
    ),
    "total_ends": HelpText(
        "All tana threads across the beam",
        "بیم پر تانے کے کل دھاگے",
        "4,788", formula="EPI × Width + Selvedge", type="Calc",
    ),
    "reed_width": HelpText(
        "Width of the tana in the reed, before the cloth narrows",
        "ریڈ پر تانے کی چوڑائی",
        "66.15", formula="Width × (1 + Bana Crimp)", type="Calc",
    ),
    "tana_lbs_m": HelpText(
        "Weight of tana yarn in one meter of cloth",
        "ایک میٹر کپڑے میں تانے کا وزن (پاؤنڈ)",
        "0.2244", formula="Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count)", type="Calc",
    ),
    "bana_lbs_m": HelpText(
        "Weight of bana yarn in one meter of cloth",
        "ایک میٹر کپڑے میں بانے کا وزن (پاؤنڈ)",
        "0.1952", formula="PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count)", type="Calc",
    ),
    "yarn_lbs_m": HelpText(
        "Total yarn to buy for one meter",
        "ایک میٹر کے لیے کل دھاگہ، ضیاع سمیت",
        "0.4322", formula="(Tana + Bana Pounds/m) × (1 + Wastage)", type="Calc",
    ),
    "picks_per_m": HelpText(
        "Picks in one meter; used for pick-based pay and conversion bills",
        "ایک میٹر میں کل پک",
        "2,677", formula="PPI × 39.37", type="Calc",
    ),
    "gsm": HelpText(
        "Weight of one square meter of cloth in grams",
        "ایک مربع میٹر کپڑے کا وزن گرام میں",
        "119", formula="(Tana + Bana Pounds/m) × 453.59 ÷ (Width × 0.0254)", type="Calc",
    ),
    "than_length": HelpText(
        "Normal length of one roll",
        "ایک تھان کی معیاری لمبائی",
        "100", type="Input",
    ),
    "rate_printed": HelpText(
        "Default price per meter of printed cloth",
        "پرنٹڈ مال کا معیاری ریٹ فی میٹر",
        "280", type="Input",
    ),
    "rate_packed": HelpText(
        "Default price per piece of packed cloth",
        "پیکڈ مال کا معیاری ریٹ فی پیس",
        "950", type="Input",
    ),
    "conversion_rate": HelpText(
        "Default job-work fee per pick",
        "جاب ورک (کنورژن) کی فیس فی پک",
        "0.30", type="Input",
    ),
    "contract_rate": HelpText(
        "Weaver rate per meter for each grade",
        "بُنکر کا فی میٹر ریٹ",
        "A 20 · B 15", type="Linked (Rate Card)",
    ),
    "expected_m_day": HelpText(
        "Meters one loom can weave in a day, per loom type",
        "ایک لوم ایک دن میں کتنے میٹر بنا سکتی ہے",
        "140 rpm → 60.2", formula="RPM × 60 × 24 × target efficiency ÷ picks per meter", type="Calc",
    ),
    "latest_cost": HelpText(
        "Latest cost of one meter, from the Cost Sheet",
        "کاسٹ شیٹ کے مطابق ایک میٹر کی تازہ ترین لاگت",
        "263.33", formula="From the Cost Sheet", type="Calc",
    ),
    "sale_rate": HelpText(
        "Default price per meter (grey, printed) and per piece (packed)",
        "کورے، پرنٹڈ اور پیکڈ مال کا معیاری ریٹ", "200 / 280 / 950", type="Input",
    ),
}  # fmt: skip

# Part 19: "These definitions are also the default help text for the related fields."
_BORA = HelpText("Yarn bag, usually 100 Pounds", "بوری: دھاگے کا تھیلا، عام طور پر 100 پاؤنڈ")
_COUNT = HelpText("Yarn thickness; higher = finer", "کاؤنٹ: دھاگے کی موٹائی؛ زیادہ کاؤنٹ = باریک دھاگہ")
_LOT = HelpText("One batch of yarn from one bill", "لاٹ: ایک بل سے آنے والے دھاگے کی کھیپ")
_BEAM = HelpText("Roller holding sized tana", "بیم: سائز شدہ تانے والا بیلن")
_ENDS = HelpText("Tana threads; per inch", "اینڈز: تانے کے دھاگے؛ فی انچ")
_THAN = HelpText("Roll of grey cloth", "تھان: کورے کپڑے کا رول")
_BILL = HelpText("Payable / receivable", "بل: ہم نے دینا ہے؛ انوائس: انہوں نے دینا ہے")
_CREDIT = HelpText("Highest receivable or payable; days to pay", "کریڈٹ حد / دن: زیادہ سے زیادہ ادھار؛ ادائیگی کے دن")
_GATEPASS = HelpText(
    "Record of sold goods leaving the factory in a vehicle",
    "گیٹ پاس: فروخت شدہ مال کے گاڑی میں فیکٹری سے نکلنے کا ریکارڈ",
)
_GSM = HelpText("Grams per square meter", "جی ایس ایم: ایک مربع میٹر کا وزن گرام میں", type="Calc")
_EFFICIENCY = HelpText(
    "Real meters ÷ possible meters", "ایفیشنسی: اصل میٹر ÷ ممکنہ میٹر",
    formula="Real meters ÷ possible meters", type="Calc",
)  # fmt: skip


def _t(english: str, urdu: str, formula: str = "") -> HelpText:
    """A written text (PF-12); a formula marks the field as calculated."""
    return HelpText(english, urdu, formula=formula, type="Calc" if formula else "")


# The same meaning on every screen that has the name.
_WRITTEN = {
    # entries
    "doc_no": _t("Number of this entry, given by the app", "اس اندراج کا نمبر، ایپ خود دیتی ہے"),
    "date": _t("Date of the entry", "اندراج کی تاریخ"),
    "status": _t("Whether the entry is active or cancelled", "اندراج برقرار ہے یا منسوخ"),
    "created_by": _t("User who made the entry", "جس صارف نے اندراج کیا"),
    "party_id": _t("Party this entry is with", "وہ پارٹی جس کے ساتھ یہ اندراج ہے"),
    "party_name": _t("Name of the party", "پارٹی کا نام"),
    "owner": _t("Whose goods these are: our own or a job-work client's", "مال کس کا ہے: ہمارا یا جاب ورک گاہک کا"),
    "order_id": _t("Job Work Order this entry belongs to", "جاب ورک آرڈر جس کا یہ اندراج ہے"),
    "quality_id": _t("Cloth quality (recipe)", "کپڑے کی کوالٹی (ترکیب)"),
    "quality": _t("Cloth quality (recipe)", "کپڑے کی کوالٹی (ترکیب)"),
    "vehicle_no": _t("Number of the vehicle that carried the goods", "مال لانے یا لے جانے والی گاڑی کا نمبر"),
    "driver_name": _t("Name of the vehicle driver", "گاڑی کے ڈرائیور کا نام"),
    "driver_phone": _t("Driver's phone number", "ڈرائیور کا فون نمبر"),
    "notes": _t("Any remark you want to keep", "کوئی بھی یادداشت جو رکھنی ہو"),
    "gatepass_no": _t(
        "Gatepass number from the old gatepass system; blank when it is switched off",
        "پرانے گیٹ پاس نظام کا نمبر؛ بند ہونے پر خالی رہتا ہے",
    ),
    "due_date": _t("Last date to pay", "ادائیگی کی آخری تاریخ", "Bill date plus credit days"),
    "debit_note_no": _t("Number of the debit note made for the claim", "کلیم کے لیے بنائے گئے ڈیبٹ نوٹ کا نمبر"),
    "yarn_type": _t("Material of the yarn", "دھاگے کی قسم (مٹیریل)"),
    "use": _t("Whether the yarn is for tana or bana", "دھاگہ تانے کے لیے ہے یا بانے کے لیے"),
    "length": _t("Tana length on the beam, in meters", "بیم پر تانے کی لمبائی، میٹر میں"),
    "yarn_lbs": _t(
        "Raw yarn in the beam, without size",
        "بیم میں کچے دھاگے کا وزن، مایہ کے بغیر",
        "Ends × Beam Length × 1.0936 ÷ (840 × Count)",
    ),
    "pickup_pct": _t(
        "Weight added by size",
        "مایہ سے بڑھا ہوا وزن، فیصد میں",
        "(Beam weight − Yarn in beam) ÷ Yarn in beam × 100",
    ),
    "loom_id": _t("Loom number", "لوم"),
    "loom_no": _t("Number of the loom", "لوم کا نمبر"),
    "weaver_id": _t("Weaver who ran the loom in this shift", "اس شفٹ میں لوم چلانے والا کاریگر"),
    "stop_reason": _t("Why the loom stopped", "لوم رکنے کی وجہ"),
    "grade": _t("Quality grade of the cloth", "کپڑے کا درجہ (گریڈ)"),
    "meters": _t("Length of cloth, in meters", "کپڑے کی لمبائی، میٹر میں"),
    "active": _t("Untick to stop using it in new entries", "نئے اندراج میں استعمال بند کرنے کے لیے نشان ہٹائیں"),
    "name": _t("Name", "نام"),
    "address": _t("Postal address", "پتہ"),
    "phone": _t("Phone number", "فون نمبر"),
    "cnic": _t("National identity card number", "قومی شناختی کارڈ نمبر"),
    "opening_date": _t("Date the opening balance is as of", "ابتدائی بیلنس کس تاریخ کا ہے"),
    "adjusted": _t("Quantity changed by stock adjustments", "اسٹاک ایڈجسٹمنٹ سے بدلی گئی مقدار"),
    "days": _t("Days it has been in stock", "کتنے دن سے اسٹاک میں ہے"),
}

# Where the name means something of its own on one screen.
_WRITTEN_KEYS = {
    "bora_entry.party_id": _t(
        "Supplier or job-work client who sent the yarn", "دھاگہ بھیجنے والا سپلائر یا جاب ورک گاہک"
    ),
    "bora_entry.invoice_no": _t("Supplier's own bill or challan number", "سپلائر کا اپنا بل یا چالان نمبر"),
    "bora_entry.credit_days": _t("Days allowed to pay this bill", "یہ بل ادا کرنے کے لیے دنوں کی مہلت"),
    "bora_entry.paid_now": _t("Money paid at the time of entry", "اندراج کے وقت ادا کی گئی رقم"),
    "bora_entry.paid_from": _t("Cash or bank account that paid", "جس نقد یا بینک کھاتے سے ادائیگی ہوئی"),
    "bora_entry.claim_supplier": _t("Claim the short weight from the supplier", "کم وزن کا کلیم سپلائر پر ڈالیں"),
    "bora_entry.total_bags": _t("Bags in all lines", "تمام سطروں کی کل بوریاں", "Sum of bags of all lines"),
    "bora_entry.total_lbs": _t(
        "Weight that goes into stock", "اسٹاک میں جانے والا کل وزن", "Sum of weighed Pounds of all lines"
    ),
    "bora_entry.short_excess_lbs": _t(
        "Difference from the billed weight; minus means short",
        "بل کے وزن سے فرق؛ منفی کا مطلب کمی",
        "Weighed Pounds − Bill Pounds",
    ),
    "bora_entry.bill_total": _t("Amount of the supplier's bill", "سپلائر کے بل کی رقم", "Sum of line amounts"),
    "bora_entry.claim_amount": _t(
        "Value of the short weight claimed", "کم وزن کے کلیم کی رقم", "Short Pounds ÷ 10 × Rate per 10 Pounds"
    ),
    "bora_entry.weight_unit": _t(
        "The unit this line's weights are typed in; stock and price stay in Pounds",
        "اس سطر کا وزن کس اکائی میں لکھا گیا ہے؛ اسٹاک اور ریٹ پاؤنڈ میں رہتے ہیں",
    ),
    "bora_entry.lbs_per_bag": _t("Weight of one bag in the line's Weight Unit", "ایک بوری کا وزن، سطر کی اکائی میں"),
    "bora_entry.bill_lbs": _t(
        "Weight the supplier charges for", "وہ وزن جس کا سپلائر پیسہ لیتا ہے", "Bags × Pounds per bag"
    ),
    "bora_entry.weighed_lbs": _t("Weight found on our scale", "ہمارے کانٹے پر تولا گیا وزن"),
    "bora_entry.rate_per_10": _t("Price of 10 Pounds of yarn", "10 پاؤنڈ دھاگے کا ریٹ"),
    "bora_entry.rate_per_bag": _t("Price of one bag", "ایک بوری کا ریٹ", "Amount ÷ Bags"),
    "bora_entry.rate_per_lb": _t("Price of one Pound", "ایک پاؤنڈ کا ریٹ", "Rate per 10 Pounds ÷ 10"),
    "bora_entry.cost_per_lb": _t(
        "Cost of one Pound in stock", "اسٹاک میں ایک پاؤنڈ کی لاگت", "Amount ÷ Weighed Pounds"
    ),
    "bora_entry.amount": _t("Amount of this line", "اس سطر کی رقم", "Bill Pounds ÷ 10 × Rate per 10 Pounds"),
    "sizing_input.party_id": _t("Sizing factory that receives the yarn", "دھاگہ لینے والی سائزنگ فیکٹری"),
    "sizing_input.beam_length": _t(
        "Tana length wanted on each beam, in meters", "ہر بیم پر مطلوبہ تانے کی لمبائی، میٹر"
    ),
    "sizing_input.beams": _t("Number of beams to be made", "کتنے بیم بنانے ہیں"),
    "sizing_input.rate": _t("Sizing charge per beam or per Pound", "سائزنگ کی اجرت، فی بیم یا فی پاؤنڈ"),
    "sizing_input.rate_basis": _t("Whether the rate is per beam or per Pound", "ریٹ فی بیم ہے یا فی پاؤنڈ"),
    "sizing_input.weight": _t("Yarn sent, in Pounds", "بھیجا گیا دھاگہ، پاؤنڈ میں"),
    "sizing_input.yarn_needed": _t(
        "Yarn the ordered beams need",
        "مطلوبہ بیموں کے لیے درکار دھاگہ",
        "Ends × Beam Length × 1.0936 ÷ (840 × Count) × Beams",
    ),
    "sizing_input.spare": _t(
        "Yarn sent above the need; minus means short",
        "ضرورت سے زائد دھاگہ؛ منفی کا مطلب کمی",
        "Weight sent − Yarn needed",
    ),
    "sizing_input.expected_cloth": _t(
        "Cloth one beam should give", "ایک بیم سے متوقع کپڑا", "Beam Length ÷ (1 + Tana Crimp)"
    ),
    "sizing_input.expected_bill": _t(
        "Sizing charge expected", "متوقع سائزنگ بل", "Rate × number of beams, or Rate × Pounds sent"
    ),
    "sizing_output.input_id": _t("Sizing Input these beams came from", "جس سائزنگ ان پٹ سے یہ بیم آئے"),
    "sizing_output.returned": _t("Yarn the sizing factory sent back, in Pounds", "سائزنگ سے واپس آیا دھاگہ، پاؤنڈ میں"),
    "sizing_output.close": _t("Tick when nothing more will come back", "جب مزید کچھ واپس نہ آنا ہو تو نشان لگائیں"),
    "sizing_output.claim_unreturned": _t(
        "Claim the missing yarn from the sizing factory", "کم دھاگے کا کلیم سائزنگ والے پر ڈالیں"
    ),
    "sizing_output.claim_amount": _t("Amount claimed for missing yarn", "کم دھاگے کے کلیم کی رقم"),
    "sizing_output.claim_expected": _t(
        "Value of the unreturned yarn", "واپس نہ آنے والے دھاگے کی قیمت", "Unreturned Pounds × lot cost per Pound"
    ),
    "sizing_output.bill": _t("Sizing factory's bill amount", "سائزنگ والے کے بل کی رقم"),
    "sizing_output.expected_bill": _t(
        "Sizing charge expected", "متوقع سائزنگ بل", "Rate × number of beams, or Rate × Pounds charged"
    ),
    "sizing_output.wastage": _t(
        "Yarn lost in sizing, found when the order is closed",
        "سائزنگ میں ضائع ہوا دھاگہ، آرڈر بند ہونے پر",
        "Sent − yarn in all beams − all returned",
    ),
    "sizing_output.wastage_pct": _t(
        "Sizing wastage as a percentage", "سائزنگ کا ضیاع فیصد میں", "Wastage ÷ Sent × 100"
    ),
    "sizing_output.weight": _t("Weight of sized yarn on the beam, in Pounds", "بیم پر مایہ لگے دھاگے کا وزن، پاؤنڈ"),
    "direct_beam.party_id": _t(
        "Client who sent the beams, or who sold them", "بیم بھیجنے والا گاہک، یا بیچنے والی پارٹی"
    ),
    "direct_beam.weight": _t("Weight of sized yarn on the beam, in Pounds", "بیم پر مایہ لگے دھاگے کا وزن، پاؤنڈ"),
    "direct_beam.rate": _t("Price of one bought beam", "خریدے گئے ایک بیم کی قیمت"),
    "direct_beam.amount": _t(
        "Supplier bill for bought beams", "خریدے گئے بیموں کا سپلائر بل", "Rate per beam × number of beams"
    ),
    "direct_beam.due_date": _t("Date the bill must be paid", "بل ادا کرنے کی تاریخ", "Date + credit days"),
    "client_beams.party_id": _t("Client who sent the beams", "بیم بھیجنے والا گاہک"),
    "client_beams.weight": _t("Weight of sized yarn on the beam, in Pounds", "بیم پر مایہ لگے دھاگے کا وزن، پاؤنڈ"),
    "beam_loading.fitter_id": _t("Fitter who knotted the beam on the loom", "لوم پر بیم جوڑنے والا فٹر (گنڈھائی)"),
    "beam_loading.weavers": _t("Weaver of each shift for this beam", "اس بیم پر ہر شفٹ کا کاریگر"),
    "beam_loading.expected_finish": _t("Date the beam is expected to finish", "بیم ختم ہونے کی متوقع تاریخ"),
    "beam_transfer.loom_id": _t("Loom the beam is on now", "جس لوم پر بیم اس وقت لگا ہے"),
    "beam_transfer.beam_id": _t("Which beam, on a two-beam loom", "دو بیم والے لوم پر کون سا بیم"),
    "beam_transfer.to_loom_id": _t("Loom the beam moves to", "بیم جس لوم پر منتقل ہوگا"),
    "beam_transfer.meters_left": _t("Tana left on the beam when moved", "منتقلی کے وقت بیم پر بچا تانا، میٹر"),
    "beam_transfer.move_reason": _t("Why the beam is moved", "بیم منتقل کرنے کی وجہ"),
    "bana_issue.loom_id": _t("Loom that receives the bana", "جس لوم کو بانا دیا گیا"),
    "bana_issue.beam_id": _t("Which beam, on a two-beam loom", "دو بیم والے لوم پر کون سا بیم"),
    "bana_issue.bana_lot_id": _t("Bana yarn lot given to the loom", "لوم کو دیا گیا بانے کا لاٹ"),
    "bana_issue.bana_lbs": _t("Bana yarn given to the loom, in Pounds", "لوم کو دیا گیا بانا، پاؤنڈ"),
    "beam_finish.load_id": _t("Beam loading that is being finished", "جو لوڈ شدہ بیم ختم ہو رہا ہے"),
    "beam_finish.meters_left": _t("Tana left on the beam, in meters", "بیم پر بچا ہوا تانا، میٹر میں"),
    "beam_finish.beam_end": _t(
        "What to do with the left yarn: waste or reuse", "بچے دھاگے کا کیا کریں: ضیاع یا دوبارہ استعمال"
    ),
    "beam_finish.last_than_crosses": _t(
        "The last than will be cut together with the next beam", "آخری تھان اگلے بیم کے ساتھ اترے گا"
    ),
    "production.shift": _t("Shift of this entry", "اس اندراج کی شفٹ"),
    "production.pick_counter": _t("Reading of the loom's pick counter", "لوم کے پک میٹر کی ریڈنگ"),
    "production.meters": _t("Cloth woven in this shift, in meters", "اس شفٹ میں بُنا گیا کپڑا، میٹر"),
    "production.bana_lot_id": _t("Bana yarn lot given to the loom", "لوم کو دیا گیا بانے کا لاٹ"),
    "production.bana_lbs": _t("Bana yarn given to the loom, in Pounds", "لوم کو دیا گیا بانا، پاؤنڈ"),
    "production.stop_min": _t("Minutes the loom was stopped", "لوم کتنے منٹ بند رہا"),
    "production.max_meters": _t(
        "Most the loom can weave in this shift",
        "اس شفٹ میں لوم زیادہ سے زیادہ کتنا بُن سکتا ہے",
        "RPM × 60 ÷ (PPI × 39.37) × shift hours",
    ),
    "production.running_efficiency": _t(
        "Efficiency counting only the running time",
        "صرف چلنے کے وقت کی ایفیشنسی",
        "Meters ÷ (RPM × (shift minutes − stop minutes) ÷ (PPI × 39.37)) × 100",
    ),
    "production.bana_expected": _t(
        "Bana these meters should use", "ان میٹروں پر متوقع بانا", "Meters × bana Pounds per meter"
    ),
    "production.picks": _t("Picks woven", "بُنے گئے پک", "Meters × PPI (× 1.0936 if the pick rate is per yard)"),
    "production.tana_used": _t("Tana used from the beam", "بیم سے استعمال ہوا تانا", "Meters × (1 + Tana Crimp)"),
    "doffing.prev_beam_id": _t("Earlier beam, if this than began on it", "اگر تھان پچھلے بیم پر شروع ہوا تو وہ بیم"),
    "doffing.prev_meters": _t("Meters of this than woven from the earlier beam", "تھان کے وہ میٹر جو پچھلے بیم سے بنے"),
    "doffing.meters": _t("Measured length of the than, in meters", "تھان کی ناپی ہوئی لمبائی، میٹر"),
    "doffing.fault_notes": _t("Faults seen in the cloth", "کپڑے میں نظر آنے والے نقص"),
    "doffing.weight_kg": _t("Weight of the than in kg", "تھان کا وزن، کلوگرام"),
    "doffing.cost": _t("Cost of this than", "اس تھان کی لاگت", "From the monthly cost sheet"),
    "loom_state.state": _t("What the loom is doing now", "لوم اس وقت کس حالت میں ہے"),
    "loom_state.time": _t("Time the status changed", "حالت بدلنے کا وقت"),
    "job_order.party_id": _t("Client who wants the cloth woven", "کپڑا بُنوانے والا گاہک"),
    "job_order.meters": _t("Cloth ordered, in meters", "آرڈر کیا گیا کپڑا، میٹر"),
    "job_order.rate": _t("Weaving fee agreed with the client", "گاہک سے طے شدہ بُنائی کی اجرت"),
    "job_order.rate_basis": _t("Whether the fee is per pick or per meter", "اجرت فی پک ہے یا فی میٹر"),
    "job_order.wastage_pct": _t("Yarn wastage the client allows", "گاہک کی طرف سے منظور شدہ دھاگے کا ضیاع"),
    "job_order.processing_allowed": _t(
        "Whether we may print or pack this client's cloth", "کیا ہم اس گاہک کا کپڑا پرنٹ یا پیک کر سکتے ہیں"
    ),
    "job_order.closed": _t("Tick when the order is finished", "آرڈر مکمل ہونے پر نشان لگائیں"),
    "job_work_delivery.party_id": _t("Client receiving the cloth", "کپڑا وصول کرنے والا گاہک"),
    "job_work_delivery.than_id": _t("Than being delivered", "جو تھان دیا جا رہا ہے"),
    "job_work_delivery.meters": _t("Meters delivered", "دیے گئے میٹر"),
    "job_work_delivery.ppi": _t("Picks per inch used for the bill", "بل میں استعمال ہونے والے فی انچ پک"),
    "job_work_delivery.picks": _t("Picks charged", "بل والے پک", "Meters × PPI (× 1.0936 if the rate is per yard)"),
    "job_work_delivery.rate": _t("Weaving fee from the order", "آرڈر والی بُنائی کی اجرت"),
    "job_work_delivery.tax": _t("Sales tax on the conversion bill", "بُنائی کے بل پر سیلز ٹیکس"),
    "job_work_delivery.rate_basis": _t("Whether the fee is per pick or per meter", "اجرت فی پک ہے یا فی میٹر"),
    "job_work_delivery.amount": _t(
        "Conversion bill amount", "کنورژن بل کی رقم", "From meters and the order's rate, on the order's basis"
    ),
    "job_work_delivery.credit_days": _t("Days the client has to pay", "گاہک کو ادائیگی کی مہلت، دن"),
    "waste_sale.party_id": _t("Buyer of the waste", "ویسٹ خریدنے والا"),
    "waste_sale.weight": _t("Waste sold, in Pounds", "بیچا گیا ویسٹ، پاؤنڈ"),
    "waste_sale.rate": _t("Price of one Pound of waste", "ایک پاؤنڈ ویسٹ کا ریٹ"),
    "waste_sale.amount": _t("Sale amount", "فروخت کی رقم", "Weight × Rate per Pound"),
    "waste_sale.credit_days": _t("Days the buyer has to pay", "خریدار کو ادائیگی کی مہلت، دن"),
    "waste_sale.received_now": _t("Money received at the time of sale", "فروخت کے وقت وصول شدہ رقم"),
    "waste_sale.received_into": _t("Cash or bank account that got the money", "جس نقد یا بینک کھاتے میں رقم آئی"),
    "stock_adjustment.place": _t("Store or stage where the stock was counted", "جس گودام یا مرحلے کا اسٹاک گنا گیا"),
    "stock_adjustment.waste_source": _t("Kind of waste counted", "گنے گئے ویسٹ کی قسم"),
    "stock_adjustment.counted": _t("Quantity found by counting", "گنتی میں ملی مقدار"),
    "stock_adjustment.adjust_reason": _t("Why the count differs", "فرق کی وجہ"),
    "stock_adjustment.system": _t("Quantity the app shows now", "ایپ کے مطابق موجودہ مقدار", "Sum of stock movements"),
    "stock_adjustment.difference": _t("Gain or loss to be posted", "اضافہ یا کمی جو درج ہوگی", "Counted − System"),
    "payment.party_id": _t("Party being paid", "جس پارٹی کو ادائیگی ہو رہی ہے"),
    "payment.amount": _t("Money being paid", "ادا کی جانے والی رقم"),
    "payment.account_id": _t("Cash or bank account that pays", "جس نقد یا بینک کھاتے سے ادائیگی ہو"),
    "payment.mode": _t("How it is paid: cash, bank transfer or cheque", "طریقہ ادائیگی: نقد، بینک ٹرانسفر یا چیک"),
    "payment.cheque_no": _t("Number printed on the cheque", "چیک پر لکھا نمبر"),
    "payment.cheque_date": _t("Date written on the cheque", "چیک پر لکھی تاریخ"),
    "payment.reference": _t("Bank or slip reference", "بینک یا رسید کا حوالہ"),
    "payment.allocated": _t("Part of the payment set against this bill", "ادائیگی کا وہ حصہ جو اس بل میں لگا"),
    "payment.advance": _t(
        "Money not set against any bill; used on later bills",
        "کسی بل میں نہ لگی رقم؛ اگلے بلوں میں استعمال ہوگی",
        "Amount paid − amount allocated",
    ),
    "payment.bill_date": _t("Date of the bill", "بل کی تاریخ"),
    "payment.balance": _t("Still unpaid on this bill", "اس بل پر باقی رقم", "Bill total − payments set against it"),
    "yarn_return.entry_id": _t("Bora Entry the yarn came in on", "وہ بورا انٹری جس سے دھاگہ آیا تھا"),
    "yarn_return.party_id": _t("Supplier the yarn goes back to", "وہ سپلائر جسے دھاگہ واپس جا رہا ہے"),
    "yarn_return.lot_id": _t("Lot that is being returned", "جو لاٹ واپس کی جا رہی ہے"),
    "yarn_return.bags": _t("Number of bags returned", "واپس کی گئی بوریوں کی تعداد"),
    "yarn_return.lbs": _t("Weight returned in pounds", "واپس کیا گیا وزن (پاؤنڈ)", "Bags × Pounds per bag of the lot"),
    "yarn_return.rate_per_lb": _t("Rate of the lot per pound", "لاٹ کا ریٹ فی پاؤنڈ"),
    "yarn_return.amount": _t(
        "Value of the yarn returned; the payable to the supplier goes down by this much",
        "واپس کیے گئے دھاگے کی قیمت؛ سپلائر کا اتنا قرض کم ہوگا",
        "Pounds × rate per Pound",
    ),
    "yarn_return.return_reason": _t("Why the yarn goes back", "دھاگہ واپس کرنے کی وجہ"),
    "process_issue.process_type_id": _t(
        "Process the cloth is sent for, such as printing",
        "کپڑا کس کام کے لیے بھیجا جا رہا ہے، مثلاً پرنٹنگ",
    ),
    "process_issue.party_id": _t(
        "Printer or packer the cloth goes to",
        "پرنٹر یا پیکر جس کے پاس کپڑا جا رہا ہے",
    ),
    "process_issue.design_id": _t(
        "Design or print number to print",
        "کون سا ڈیزائن پرنٹ ہوگا",
    ),
    "process_issue.colour_way": _t(
        "Colour way of the design",
        "ڈیزائن کا رنگ",
    ),
    "process_issue.packing_spec_id": _t(
        "Piece length and packing asked for",
        "پیس کی لمبائی اور مطلوبہ پیکنگ",
    ),
    "process_issue.item_id": _t(
        "Than or printed lot sent",
        "بھیجا گیا تھان یا پرنٹ شدہ لاٹ",
    ),
    "process_issue.meters": _t(
        "Meters sent; blank sends all that is in stock",
        "بھیجے گئے میٹر؛ خالی ہو تو سارا اسٹاک جاتا ہے",
    ),
    "process_issue.owner": _t(
        "Whose cloth this is: our own or a job-work client's",
        "کپڑا کس کا ہے: ہمارا یا جاب ورک گاہک کا",
    ),
    "process_issue.item_no": _t(
        "Number of the than or lot",
        "تھان یا لاٹ کا نمبر",
    ),
    "process_issue.stage": _t(
        "Grey or printed cloth",
        "گرے یا پرنٹ شدہ کپڑا",
    ),
    "process_issue.quality_id": _t(
        "Cloth quality",
        "کپڑے کی کوالٹی",
    ),
    "process_issue.grade": _t(
        "Grade of the cloth",
        "کپڑے کا گریڈ",
    ),
    "process_issue.cost": _t(
        "Cost of this than or lot, when known",
        "اس تھان یا لاٹ کی لاگت، اگر معلوم ہو",
    ),
    "process_issue.than_count": _t(
        "Number of thans sent",
        "بھیجے گئے تھانوں کی تعداد",
        "count of thans",
    ),
    "process_issue.lot_count": _t(
        "Number of printed lots sent",
        "بھیجی گئی پرنٹ شدہ لاٹس کی تعداد",
        "count of lots",
    ),
    "process_issue.cost_sent": _t(
        "Cost of all the cloth sent; blank until every item has a cost",
        "بھیجے گئے سارے کپڑے کی لاگت؛ ہر چیز کی لاگت معلوم ہونے تک خالی",
        "sum of item costs",
    ),
    "process_issue.rate": _t(
        "Processing rate agreed",
        "طے شدہ پروسیسنگ ریٹ",
    ),
    "process_issue.rate_basis": _t(
        "What the rate is charged per",
        "ریٹ کس حساب سے لگتا ہے",
    ),
    "process_issue.expected_low": _t(
        "Lowest charge to expect, at the allowed loss",
        "اجازت شدہ نقصان پر کم سے کم متوقع بل",
        "rate x quantity after allowed loss",
    ),
    "process_issue.expected_bill": _t(
        "Highest charge to expect, with no loss",
        "بغیر نقصان کے زیادہ سے زیادہ متوقع بل",
        "rate x quantity",
    ),
    "process_issue.expected_back": _t(
        "Date the cloth should come back",
        "کپڑا واپس آنے کی متوقع تاریخ",
    ),
    "process_issue.vehicle_no": _t(
        "Vehicle that carries the cloth",
        "کپڑا لے جانے والی گاڑی",
    ),
    "process_issue.driver_name": _t(
        "Driver of the vehicle",
        "گاڑی کا ڈرائیور",
    ),
    "process_issue.notes": _t(
        "Any note about this entry",
        "اس اندراج سے متعلق نوٹ",
    ),
    "inhouse_packing.item_id": _t("Printed lot or grey than to pack", "پیک کرنے کے لیے پرنٹڈ لاٹ یا گرے تھان"),
    "inhouse_packing.meters": _t("Meters taken from it", "اس میں سے لیے گئے میٹر"),
    "inhouse_packing.piece_length_m": _t("Length of one piece in meters", "ایک پیس کی لمبائی میٹر میں"),
    "inhouse_packing.pieces_per_pack": _t("Pieces in one pack", "ایک پیک میں پیس"),
    "inhouse_packing.pieces": _t("Pieces packed", "کتنے پیس پیک ہوئے"),
    "inhouse_packing.fents": _t("Short leftover lengths, in meters", "بچے ہوئے چھوٹے ٹکڑے، میٹر میں"),
    "inhouse_packing.material_cost": _t("Poly bags, cartons and labels", "پولی بیگ، کارٹن اور لیبل کا خرچ"),
    "inhouse_packing.employee_id": _t("Worker who packed, and how many pieces", "کس مزدور نے کتنے پیس پیک کیے"),
    "inhouse_packing.carton_nos": _t("Carton or bale numbers", "کارٹن یا بیل نمبر"),
    "inhouse_packing.meters_used": _t("Meters used by the pieces", "پیسوں میں لگے میٹر", "pieces x piece length"),
    "inhouse_packing.loss": _t("Cloth lost in packing", "پیکنگ میں ضائع کپڑا", "meters taken - meters used - fents"),
    "inhouse_packing.cloth_cost": _t("Cost of the cloth used", "استعمال ہوئے کپڑے کی لاگت", "sum of source costs"),
    "inhouse_packing.cost_per_meter": _t(
        "Cost of one meter packed", "ایک پیک میٹر کی لاگت", "(cloth + material) / meters out"
    ),
    "inhouse_packing.cost_per_unit": _t("Cost of one piece", "ایک پیس کی لاگت", "cost per meter x piece length"),
    "inhouse_packing.packing_spec_id": _t("Piece length and pieces per pack", "پیس لمبائی اور فی پیک پیس"),
    "inhouse_packing.item_no": _t("Number of the than or lot", "تھان یا لاٹ کا نمبر"),
    "inhouse_packing.stage": _t("Grey or printed cloth", "گرے یا پرنٹڈ کپڑا"),
    "inhouse_packing.cost": _t("Cost of the cloth taken", "لیے گئے کپڑے کی لاگت"),
    "unpack.lot_id": _t("Packed lot to open", "کھولنے کے لیے پیک لاٹ"),
    "unpack.units": _t("How many pieces or packs to open", "کتنے پیس یا پیک کھولنے ہیں"),
    "unpack.unpack_reason": _t("Why the goods are opened", "مال کیوں کھولا جا رہا ہے"),
    "unpack.repack": _t("Pack the cloth again in this entry", "اسی اندراج میں دوبارہ پیک کریں"),
    "unpack.piece_length_m": _t("Length of one new piece in meters", "نئے پیس کی لمبائی میٹر میں"),
    "unpack.pieces": _t("Pieces packed again", "دوبارہ پیک ہوئے پیس"),
    "unpack.fents": _t("Short leftover lengths, in meters", "بچے ہوئے چھوٹے ٹکڑے، میٹر میں"),
    "unpack.material_cost": _t("Poly bags, cartons and labels", "پولی بیگ، کارٹن اور لیبل کا خرچ"),
    "unpack.employee_id": _t("Worker who packed, and how many pieces", "کس مزدور نے کتنے پیس پیک کیے"),
    "unpack.notes": _t("Any note about this entry", "اس اندراج سے متعلق نوٹ"),
    "unpack.lot_no": _t("Number of the lot opened", "کھولی گئی لاٹ کا نمبر"),
    "unpack.unit": _t("Unit of the lot", "لاٹ کا یونٹ"),
    "unpack.meters": _t("Cloth in the units opened", "کھولے گئے مال کے میٹر"),
    "unpack.quality_id": _t("Cloth quality", "کپڑے کی کوالٹی"),
    "unpack.owner": _t("Own or client cloth", "اپنا یا گاہک کا کپڑا"),
    "unpack.loss": _t("Cloth lost in repacking", "دوبارہ پیکنگ میں ضائع کپڑا"),
    "unpack.cost_per_unit": _t("Cost of one new piece", "نئے پیس کی لاگت"),
    "unpack.cost_per_meter": _t("Cost of one meter", "ایک میٹر کی لاگت"),
    "inhouse_packing.output_unit": _t("Unit the lot is counted in", "لاٹ کس یونٹ میں گنی جائے"),
    "inhouse_packing.pieces_per_unit": _t("Pieces in one unit of the lot", "لاٹ کے ایک یونٹ میں پیس"),
    "yarn_stock.purchase_return": _t(
        "Yarn returned to the supplier or client, Pounds", "سپلائر یا گاہک کو واپس دیا گیا دھاگہ، پاؤنڈ"
    ),
    "yarn_stock.use_change": _t("Pounds moved between Tana and Bana", "تانا اور بانا کے درمیان منتقل پاؤنڈ"),
    "beam_stock.source": _t("Made by sizing or received ready", "سائزنگ سے بنا یا تیار وصول ہوا"),
    "grey_cloth_stock.design": _t("Printed design", "پرنٹ ڈیزائن"),
    "grey_cloth_stock.lots": _t("Number of lots", "لاٹوں کی تعداد"),
    "grey_cloth_stock.quantity": _t("Quantity in stock", "اسٹاک میں مقدار"),
    "grey_cloth_stock.unit": _t("Meters, pieces or packs", "میٹر، پیس یا پیک"),
    "grey_cloth_stock.item_no": _t("Lot number", "لاٹ نمبر"),
    "grey_cloth_stock.source": _t("Entry that made it", "کس اندراج سے بنا"),
    "grey_cloth_stock.made_on": _t("Date it was made", "بننے کی تاریخ"),
    "grey_cloth_stock.grey": _t("Grey cloth in the factory", "فیکٹری میں گرے کپڑا"),
    "grey_cloth_stock.grey_out": _t("Grey cloth at printers", "پرنٹر کے پاس گرے کپڑا"),
    "grey_cloth_stock.printed": _t("Printed cloth in the factory", "فیکٹری میں پرنٹڈ کپڑا"),
    "grey_cloth_stock.printed_out": _t("Printed cloth at packers", "پیکر کے پاس پرنٹڈ کپڑا"),
    "grey_cloth_stock.packed": _t("Packed pieces", "پیک پیس"),
    "grey_cloth_stock.fents": _t("Short lengths in meters", "چھوٹے ٹکڑے میٹر میں"),
    "grey_cloth_stock.sold": _t("Sold, not yet dispatched", "بک گیا مگر روانہ نہیں ہوا"),
    "waste_disposal.waste_source": _t("Kind of waste", "ضائع مال کی قسم"),
    "waste_disposal.owner": _t("Our waste or a client's", "ہمارا ویسٹ یا گاہک کا"),
    "waste_disposal.lbs": _t("Weight disposed of", "کتنا وزن نکالا"),
    "waste_disposal.action": _t("What is done with it", "اس کے ساتھ کیا کیا جائے"),
    "waste_disposal.party_id": _t("Who receives it", "کس کو دیا"),
    "waste_disposal.rate": _t("Price per Pound when the waste is sold", "بیچنے پر فی پاؤنڈ قیمت"),
    "waste_disposal.reuse_lot_id": _t("Bana lot it goes into", "کس بانا لاٹ میں ڈالا"),
    "waste_disposal.disposal_reason": _t("Why", "وجہ"),
    "waste_disposal.notes": _t("Any note about this entry", "اس اندراج سے متعلق نوٹ"),
    "waste_stock.disposed": _t("Waste disposed of", "نکالا گیا ویسٹ"),
    "than_tool.tool": _t("Regrade, split or mark as fent", "گریڈ بدلیں، کاٹیں یا فینٹ بنائیں"),
    "than_tool.than_id": _t("Than in stock", "اسٹاک میں موجود تھان"),
    "than_tool.new_grade": _t("Grade after re-inspection", "دوبارہ جانچ کے بعد گریڈ"),
    "than_tool.meters": _t("Meters on the than", "تھان کے میٹر"),
    "than_tool.cut_loss": _t("Meters lost in cutting", "کٹائی میں ضائع میٹر"),
    "than_tool.tool_reason": _t("Why", "وجہ"),
    "than_tool.than_no": _t("Than number", "تھان نمبر"),
    "than_tool.old_grade": _t("Grade before", "پہلے کا گریڈ"),
    "use_change.lot_id": _t("Yarn lot", "دھاگے کی لاٹ"),
    "use_change.to_use": _t("Store it goes to", "کس اسٹور میں جائے"),
    "use_change.lbs": _t("Weight moved", "کتنا وزن منتقل ہوا"),
    "use_change.change_reason": _t("Why", "وجہ"),
    "use_change.from_use": _t("Store it comes from", "کس اسٹور سے آیا"),
    "stock_adjustment.processed_lot_id": _t("Printed, packed or fent lot", "پرنٹڈ، پیک یا فینٹ لاٹ"),
    "stock_adjustment.issue_id": _t("Issue the cloth is out on", "کس ایشو پر کپڑا باہر ہے"),
    "stock_adjustment.item_id": _t("Than or lot on that issue", "اس ایشو کا تھان یا لاٹ"),
    "opening_yarn.owner": _t("Own stock or a client's", "اپنا مال یا کلائنٹ کا"),
    "opening_yarn.party_id": _t("The client, for their stock", "کلائنٹ، اگر اس کا مال ہے"),
    "opening_yarn.use": _t("Tana or Bana", "تانا یا بانا"),
    "opening_yarn.lot_no": _t("Lot number", "لاٹ نمبر"),
    "opening_yarn.yarn_type": _t("Yarn type", "دھاگے کی قسم"),
    "opening_yarn.count": _t("Yarn count", "دھاگے کا کاؤنٹ"),
    "opening_yarn.total_lbs": _t("Weight in stock", "اسٹاک میں وزن"),
    "opening_yarn.cost_per_lb": _t("Cost of one Pound", "ایک پاؤنڈ کی لاگت"),
    "opening_beams.owner": _t("Own stock or a client's", "اپنا مال یا کلائنٹ کا"),
    "opening_beams.party_id": _t("The client, for their stock", "کلائنٹ، اگر اس کا مال ہے"),
    "opening_beams.quality_id": _t("Cloth quality", "کپڑے کی کوالٹی"),
    "opening_beams.beam_no": _t("Beam number", "بیم نمبر"),
    "opening_beams.ends": _t("Ends on the beam", "بیم کے تار"),
    "opening_beams.length": _t("Meters left on the beam", "بیم پر باقی میٹر"),
    "opening_beams.weight": _t("Beam weight", "بیم کا وزن"),
    "opening_beams.count": _t("Yarn count", "دھاگے کا کاؤنٹ"),
    "opening_than.owner": _t("Own stock or a client's", "اپنا مال یا کلائنٹ کا"),
    "opening_than.party_id": _t("The client, for their stock", "کلائنٹ، اگر اس کا مال ہے"),
    "opening_than.quality_id": _t("Cloth quality", "کپڑے کی کوالٹی"),
    "opening_than.than_no": _t("Than number", "تھان نمبر"),
    "opening_than.meters": _t("Meters on the than", "تھان کے میٹر"),
    "opening_than.grade": _t("Grade", "گریڈ"),
    "opening_than.cost_per_m": _t("Cost of one meter", "ایک میٹر کی لاگت"),
    "opening_lot.owner": _t("Own stock or a client's", "اپنا مال یا کلائنٹ کا"),
    "opening_lot.party_id": _t("The client, for their stock", "کلائنٹ، اگر اس کا مال ہے"),
    "opening_lot.quality_id": _t("Cloth quality", "کپڑے کی کوالٹی"),
    "opening_lot.piece_length_m": _t(
        "Meters in one piece, for packed goods that may be opened later", "ایک پیس میں میٹر، پیک مال کھولنے کے لیے"
    ),
    "opening_lot.kind": _t("Printed, packed or fent", "پرنٹڈ، پیک یا فینٹ"),
    "opening_lot.lot_no": _t("Lot number", "لاٹ نمبر"),
    "opening_lot.quantity": _t("Quantity in stock", "اسٹاک میں مقدار"),
    "opening_lot.colour_way": _t("Colour way", "رنگ"),
    "opening_lot.grade": _t("Grade", "گریڈ"),
    "opening_lot.cost_per_unit": _t("Cost of one unit", "ایک یونٹ کی لاگت"),
    "opening_waste.owner": _t("Own stock or a client's", "اپنا مال یا کلائنٹ کا"),
    "opening_waste.party_id": _t("The client, for their stock", "کلائنٹ، اگر اس کا مال ہے"),
    "opening_waste.waste_source": _t("Kind of waste", "ضائع مال کی قسم"),
    "opening_waste.lbs": _t("Weight in stock", "اسٹاک میں وزن"),
    "sales_invoice.party_id": _t("Who buys", "خریدار"),
    "sales_invoice.delivery_address": _t("Where the goods go", "مال کہاں جائے گا"),
    "sales_invoice.item": _t("What is sold or moved", "کیا بیچا یا بھیجا جا رہا ہے"),
    "sales_invoice.quantity": _t("How much; empty means all of it", "مقدار؛ خالی ہو تو سارا"),
    "sales_invoice.rate": _t("Price of one unit", "ایک یونٹ کی قیمت"),
    "sales_invoice.amount": _t("Quantity times rate", "مقدار ضرب ریٹ"),
    "sales_invoice.subtotal": _t("Sum of the lines", "لائنوں کا جمع"),
    "sales_invoice.discount": _t("Taken off the amount", "رقم سے رعایت"),
    "sales_invoice.freight": _t("Freight charged", "کرایہ"),
    "sales_invoice.other_charges": _t("Other charges", "دیگر اخراجات"),
    "sales_invoice.tax": _t("Sales tax", "سیلز ٹیکس"),
    "sales_invoice.total": _t("Receivable from the buyer", "خریدار کی کل رقم"),
    "sales_invoice.received_now": _t("Money received with this sale", "اسی وقت وصول رقم"),
    "sales_invoice.received_into": _t("Account the money goes into", "رقم کس کھاتے میں گئی"),
    "sales_invoice.credit_days": _t("Days to pay", "ادائیگی کے دن"),
    "sales_invoice.due_date": _t("Pay by", "آخری تاریخ"),
    "sales_invoice.override_reason": _t("Why the credit limit is passed", "ادھار کی حد کیوں پار کی"),
    "sales_invoice.cost_of_goods": _t("What the goods cost us", "مال کی لاگت"),
    "sales_invoice.gross_profit": _t("Amount less discount and cost", "منافع"),
    "sales_invoice.cost_note": _t("Whether the cost is final or still provisional", "لاگت حتمی ہے یا عارضی"),
    "sales_invoice.vehicle_no": _t("Vehicle number", "گاڑی نمبر"),
    "sales_invoice.driver_name": _t("Driver", "ڈرائیور"),
    "sales_invoice.notes": _t("Notes", "نوٹ"),
    "other_sale.party_id": _t("Who buys", "خریدار"),
    "other_sale.delivery_address": _t("Where the goods go", "مال کہاں جائے گا"),
    "other_sale.item": _t("What is sold or moved", "کیا بیچا یا بھیجا جا رہا ہے"),
    "other_sale.quantity": _t("How much; empty means all of it", "مقدار؛ خالی ہو تو سارا"),
    "other_sale.rate": _t("Price of one unit", "ایک یونٹ کی قیمت"),
    "other_sale.amount": _t("Quantity times rate", "مقدار ضرب ریٹ"),
    "other_sale.subtotal": _t("Sum of the lines", "لائنوں کا جمع"),
    "other_sale.discount": _t("Taken off the amount", "رقم سے رعایت"),
    "other_sale.freight": _t("Freight charged", "کرایہ"),
    "other_sale.other_charges": _t("Other charges", "دیگر اخراجات"),
    "other_sale.tax": _t("Sales tax", "سیلز ٹیکس"),
    "other_sale.total": _t("Receivable from the buyer", "خریدار کی کل رقم"),
    "other_sale.received_now": _t("Money received with this sale", "اسی وقت وصول رقم"),
    "other_sale.received_into": _t("Account the money goes into", "رقم کس کھاتے میں گئی"),
    "other_sale.credit_days": _t("Days to pay", "ادائیگی کے دن"),
    "other_sale.due_date": _t("Pay by", "آخری تاریخ"),
    "other_sale.override_reason": _t("Why the credit limit is passed", "ادھار کی حد کیوں پار کی"),
    "other_sale.cost_of_goods": _t("What the goods cost us", "مال کی لاگت"),
    "other_sale.gross_profit": _t("Amount less discount and cost", "منافع"),
    "other_sale.cost_note": _t("Whether the cost is final or still provisional", "لاگت حتمی ہے یا عارضی"),
    "other_sale.vehicle_no": _t("Vehicle number", "گاڑی نمبر"),
    "other_sale.driver_name": _t("Driver", "ڈرائیور"),
    "other_sale.notes": _t("Notes", "نوٹ"),
    "dispatch_gatepass.vehicle_no": _t("Vehicle number", "گاڑی نمبر"),
    "dispatch_gatepass.driver_name": _t("Driver", "ڈرائیور"),
    "dispatch_gatepass.driver_phone": _t("Driver phone", "ڈرائیور کا فون"),
    "dispatch_gatepass.driver_cnic": _t("Driver CNIC", "ڈرائیور کا شناختی کارڈ"),
    "dispatch_gatepass.transporter": _t("Transport company", "ٹرانسپورٹ کمپنی"),
    "dispatch_gatepass.bilty_no": _t("Bilty number", "بلٹی نمبر"),
    "dispatch_gatepass.packages": _t("Number of packages", "پیکٹوں کی تعداد"),
    "dispatch_gatepass.loaded_by": _t("Who loaded", "کس نے لوڈ کیا"),
    "dispatch_gatepass.checked_by": _t("Who checked", "کس نے چیک کیا"),
    "dispatch_gatepass.item": _t("What is sold or moved", "کیا بیچا یا بھیجا جا رہا ہے"),
    "dispatch_gatepass.quantity": _t("How much; empty means all of it", "مقدار؛ خالی ہو تو سارا"),
    "dispatch_gatepass.notes": _t("Notes", "نوٹ"),
    "gate_left.gatepass_id": _t("Gatepass that left", "جو گیٹ پاس نکلا"),
    "gate_left.left_time": _t("Time the vehicle left", "گاڑی نکلنے کا وقت"),
    "sales_return.return_reason": _t("Why it came back", "واپسی کی وجہ"),
    "sales_return.item": _t("What is sold or moved", "کیا بیچا یا بھیجا جا رہا ہے"),
    "sales_return.quantity": _t("How much; empty means all of it", "مقدار؛ خالی ہو تو سارا"),
    "sales_return.return_grade": _t("Grade as it came back", "واپسی پر گریڈ"),
    "sales_return.amount": _t("Quantity times rate", "مقدار ضرب ریٹ"),
    "sales_return.settle": _t("Keep as advance or pay back", "ایڈوانس رکھیں یا واپس کریں"),
    "sales_return.account_id": _t("Account the refund comes from", "واپسی کس کھاتے سے"),
    "sales_return.invoice_no": _t("Invoice number", "بل نمبر"),
    "sales_return.total": _t("Receivable from the buyer", "خریدار کی کل رقم"),
    "sales_return.refund": _t("Money paid back", "واپس دی گئی رقم"),
    "sales_return.notes": _t("Notes", "نوٹ"),
    "sales_return.party_id": _t("Who buys", "خریدار"),
    "job_work_delivery.processing_charges": _t("Printing or packing charges added", "پرنٹنگ یا پیکنگ کے اخراجات"),
    "process_receipt.issue_id": _t(
        "Process Issue the cloth is coming back from", "وہ پروسیس ایشو جس کا کپڑا واپس آ رہا ہے"
    ),
    "process_receipt.quality_id": _t("Which cloth quality came back", "کس کوالٹی کا کپڑا واپس آیا"),
    "process_receipt.packing_spec_id": _t("Piece length and packing of the goods", "مال کی پیس لمبائی اور پیکنگ"),
    "process_receipt.good": _t(
        "Processed goods received in good condition: meters or pieces", "اچھی حالت میں ملا مال: میٹر یا پیس"
    ),
    "process_receipt.rejected": _t("Processed but faulty goods: meters or pieces", "خراب نکلا مال: میٹر یا پیس"),
    "process_receipt.returned": _t("Meters sent back without processing", "بغیر کام کیے واپس آئے میٹر"),
    "process_receipt.fents": _t("Short leftover lengths, in meters", "بچے ہوئے چھوٹے ٹکڑے، میٹر میں"),
    "process_receipt.close": _t("Tick when nothing more will come back", "جب مزید کچھ واپس نہیں آنا تو نشان لگائیں"),
    "process_receipt.claim_loss": _t(
        "Charge the processor for loss above the allowance", "اجازت سے زیادہ نقصان کا کلیم پروسیسر پر کریں"
    ),
    "process_receipt.claim_amount": _t("Amount claimed by debit note", "ڈیبٹ نوٹ کے ذریعے کلیم کی رقم"),
    "process_receipt.bill": _t("Processor's bill amount", "پروسیسر کے بل کی رقم"),
    "process_receipt.bill_no": _t("Number on the processor's bill", "پروسیسر کے بل کا نمبر"),
    "process_receipt.due_date": _t("Date the bill is to be paid", "بل کی ادائیگی کی تاریخ"),
    "process_receipt.notes": _t("Any note about this entry", "اس اندراج سے متعلق نوٹ"),
    "process_receipt.party_id": _t("Printer or packer it comes from", "پرنٹر یا پیکر جس سے مال آ رہا ہے"),
    "process_receipt.process_type_id": _t("Process that was done", "کون سا کام ہوا"),
    "process_receipt.design_id": _t("Design that was printed", "کون سا ڈیزائن پرنٹ ہوا"),
    "process_receipt.colour_way": _t("Colour way of the design", "ڈیزائن کا رنگ"),
    "process_receipt.owner": _t(
        "Whose cloth this is: our own or a job-work client's", "کپڑا کس کا ہے: ہمارا یا جاب ورک گاہک کا"
    ),
    "process_receipt.output_unit": _t("Unit the output is counted in", "مال کس یونٹ میں گنا جاتا ہے"),
    "process_receipt.meters_sent": _t("Meters sent on the issue", "ایشو پر بھیجے گئے میٹر"),
    "process_receipt.received_before": _t(
        "Meters on earlier receipts", "پہلی رسیدوں کے میٹر", "sum of earlier receipts"
    ),
    "process_receipt.still_before": _t(
        "Meters still at the processor before this receipt",
        "اس رسید سے پہلے پروسیسر کے پاس باقی میٹر",
        "sent - received before",
    ),
    "process_receipt.good_m": _t("Good output in meters", "اچھا مال میٹر میں"),
    "process_receipt.rejected_m": _t("Rejected output in meters", "خراب مال میٹر میں"),
    "process_receipt.meters_used": _t("Meters used by the pieces", "پیسوں میں لگے میٹر", "pieces x piece length"),
    "process_receipt.received_total": _t(
        "Meters in all buckets of this receipt", "اس رسید کے کل میٹر", "sum of the four buckets"
    ),
    "process_receipt.loss": _t(
        "Meters lost, worked out when the issue is closed",
        "ضائع ہوئے میٹر، ایشو بند ہونے پر",
        "sent - good - rejected - returned - fents",
    ),
    "process_receipt.loss_pct": _t(
        "Loss as a percent of meters sent", "بھیجے گئے میٹر کے مقابلے میں نقصان فیصد", "loss / sent x 100"
    ),
    "process_receipt.debit_note_no": _t("Debit note made for the claim", "کلیم کے لیے بنا ڈیبٹ نوٹ"),
    "process_receipt.expected_bill": _t("Bill worked out from the rate", "ریٹ کے حساب سے بل", "rate x quantity"),
    "process_receipt.charge": _t("Processing charge counted in the cost", "لاگت میں شامل پروسیسنگ خرچ"),
    "process_receipt.cloth_cost": _t("Cost of the cloth used", "استعمال ہوئے کپڑے کی لاگت"),
    "process_receipt.cost_per_unit": _t(
        "Cost of one meter or piece of output", "ایک میٹر یا پیس مال کی لاگت", "(cloth cost + charge - claim) / output"
    ),
    "process_receipt.cost_per_meter": _t(
        "Cost of one meter of output", "ایک میٹر مال کی لاگت", "(cloth cost + charge - claim) / output meters"
    ),
    "process_receipt.issue_cost_per_unit": _t(
        "Cost per unit over the whole closed issue", "پورے بند ایشو کی فی یونٹ لاگت"
    ),
    "process_receipt.issue_cost_per_meter": _t(
        "Cost per meter over the whole closed issue", "پورے بند ایشو کی فی میٹر لاگت"
    ),
    "client_yarn_return.order_id": _t("Job Work Order the yarn came in for", "وہ جاب ورک آرڈر جس کے لیے دھاگہ آیا تھا"),
    "client_yarn_return.party_id": _t("Client the yarn goes back to", "وہ گاہک جسے دھاگہ واپس جا رہا ہے"),
    "client_yarn_return.lot_id": _t("Client yarn lot that is being returned", "گاہک کے دھاگے کی جو لاٹ واپس ہو رہی ہے"),
    "client_yarn_return.lbs": _t("Weight returned in pounds", "واپس کیا گیا وزن (پاؤنڈ)"),
    "client_yarn_return.return_reason": _t("Why the yarn goes back", "دھاگہ واپس کرنے کی وجہ"),
    "client_yarn_return.vehicle_no": _t("Vehicle that carries the yarn", "دھاگہ لے جانے والی گاڑی"),
    "debit_note.party_id": _t("Party the claim is against", "جس پارٹی پر کلیم ہے"),
    "debit_note.amount": _t("Amount claimed from the party", "پارٹی سے کلیم کی گئی رقم"),
    "debit_note.bill_id": _t("Bill that the claim reduces", "جس بل سے کلیم کم ہوگا"),
    "party.party_name": _t("Name of the party", "پارٹی کا نام"),
    "party.party_type": _t("Company or person", "کمپنی یا فرد"),
    "party.roles": _t(
        "What we do with them: supplier, buyer, sizing and so on", "ان سے ہمارا کام: سپلائر، خریدار، سائزنگ وغیرہ"
    ),
    "party.contact_person": _t("Person to talk to", "رابطے کا آدمی"),
    "party.city": _t("City", "شہر"),
    "party.ntn": _t("National Tax Number", "نیشنل ٹیکس نمبر (این ٹی این)"),
    "party.strn": _t("Sales Tax Registration Number", "سیلز ٹیکس رجسٹریشن نمبر"),
    "party.opening_balance": _t("Receivable or payable when the party was added", "پارٹی درج کرتے وقت کا بقایا"),
    "party.opening_side": _t("Receivable or payable", "انہوں نے دینا ہے یا ہم نے"),
    "party.opening_reason": _t("Why the opening balance was changed", "ابتدائی بیلنس بدلنے کی وجہ"),
    "party.over_limit_action": _t(
        "Warn or block when the credit limit is crossed", "کریڈٹ حد پار ہونے پر وارننگ یا روک"
    ),
    "party.overdue_block_days": _t(
        "Block new sales if a bill is overdue more than this many days",
        "بل اتنے دنوں سے زیادہ لیٹ ہو تو نئی فروخت روک دیں",
    ),
    "party.default_rate": _t("Usual sizing rate per beam with this party", "اس پارٹی کا فی بیم سائزنگ کا معمول کا ریٹ"),
    "party.rate_grey_m": _t("Usual sale rate of one meter of grey cloth", "کورے کپڑے کا فی میٹر معمول کا فروخت ریٹ"),
    "party.rate_printed_m": _t(
        "Usual sale rate of one meter of printed cloth", "پرنٹڈ کپڑے کا فی میٹر معمول کا فروخت ریٹ"
    ),
    "party.rate_packed_m": _t(
        "Usual sale rate of one meter of packed cloth", "پیکڈ کپڑے کا فی میٹر معمول کا فروخت ریٹ"
    ),
    "party.rate_printing_m": _t("Usual printing charge per meter", "پرنٹنگ کا فی میٹر معمول کا ریٹ"),
    "party.rate_packing_pc": _t("Usual packing charge per piece", "پیکنگ کا فی پیس معمول کا ریٹ"),
    "party.rate_conversion_pick": _t("Usual job-work fee per pick", "جاب ورک کی فی پک معمول کی فیس"),
    "party.delivery_addresses": _t(
        "Places where this party takes delivery, one address per line",
        "جہاں اس پارٹی کو مال پہنچایا جاتا ہے، ہر سطر میں ایک پتہ",
    ),
    "party.cloth_held": _t(
        "Meters of cloth now lying with this processor",
        "اس پروسیسر کے پاس اس وقت پڑا کپڑا، میٹر میں",
        "Sum of stock movements at this processor",
    ),
    "employee.default_looms": _t(
        "Looms and shifts this worker runs, set on the Looms screen",
        "یہ کاریگر کن لوموں اور شفٹوں پر کام کرتا ہے، لوم اسکرین پر طے ہوتا ہے",
    ),
    "employee.working_days": _t("Days in a full month of salary", "پوری تنخواہ کے لیے مہینے کے دن"),
    "employee.ot_factor": _t("Multiplier for overtime pay", "اوور ٹائم کی اجرت کتنے گنا ہو"),
    "employee.contract_basis": _t("What a contract worker is paid for", "ٹھیکے والے کاریگر کو کس حساب سے اجرت ملتی ہے"),
    "employee.rate_override": _t(
        "A special rate for this worker instead of the rate card", "ریٹ کارڈ کے بجائے اس کاریگر کا خاص ریٹ"
    ),
    "employee.pay_cycle": _t("How often this worker is normally paid", "اس کاریگر کو عام طور پر کب ادائیگی ہوتی ہے"),
    "employee.effective_date": _t(
        "Date the new pay type or salary starts", "نئی تنخواہ یا ادائیگی کی قسم کس تاریخ سے شروع ہو"
    ),
    "employee.opening_balance": _t(
        "Wages payable (+) or advance receivable (-) on go-live day", "شروع کے دن واجب اجرت (+) یا باقی ایڈوانس (-)"
    ),
    "employee.opening_date": _t("Date of the opening balance", "ابتدائی بیلنس کی تاریخ"),
    "employee.opening_reason": _t("Why the opening balance was changed", "ابتدائی بیلنس بدلنے کی وجہ"),
    "employee.current_balance": _t(
        "Payable to the worker now; below zero is receivable from the worker",
        "اس وقت کاریگر کا ہمارے ذمے بقایا؛ منفی ہو تو کاریگر نے دینا ہے",
    ),
    "employee.pay_history": _t(
        "Every change of pay type or salary with its date", "ادائیگی کی قسم یا تنخواہ کی ہر تبدیلی تاریخ کے ساتھ"
    ),
    "rate_card.job": _t("Kind of work the rate is for", "یہ ریٹ کس کام کے لیے ہے"),
    "rate_card.basis": _t("Paid per meter, piece, beam or day", "اجرت فی میٹر، فی پیس، فی بیم یا فی دن"),
    "rate_card.quality_id": _t(
        "Cloth quality the rate is for; blank means all", "ریٹ کس کوالٹی کے لیے ہے؛ خالی ہو تو سب کے لیے"
    ),
    "rate_card.grade": _t(
        "Cloth grade the rate is for; blank means all", "ریٹ کس گریڈ کے لیے ہے؛ خالی ہو تو سب کے لیے"
    ),
    "rate_card.loom_type": _t(
        "Loom type the rate is for; blank means all", "ریٹ کس قسم کے لوم کے لیے ہے؛ خالی ہو تو سب کے لیے"
    ),
    "rate_card.rate": _t("Rupees for one meter, piece, beam or day", "ایک میٹر، پیس، بیم یا دن کی اجرت روپے میں"),
    "rate_card.effective_from": _t("First day the rate applies", "ریٹ کس تاریخ سے لاگو ہو"),
    "rate_card.effective_to": _t(
        "Last day the rate applies; blank means no end", "ریٹ کا آخری دن؛ خالی ہو تو کوئی حد نہیں"
    ),
    "rate_card.notes": _t("Any remark about this rate", "اس ریٹ کے بارے میں کوئی نوٹ"),
    "employee.name": _t("Worker's name", "کاریگر کا نام"),
    "employee.father_name": _t("Father's name", "والد کا نام"),
    "employee.job": _t("Work the employee does", "ملازم کا کام"),
    "employee.pay_type": _t("Fixed salary or paid by work", "مقررہ تنخواہ یا کام کے حساب سے"),
    "employee.rate": _t("Monthly salary", "ماہانہ تنخواہ"),
    "employee.joining_date": _t("Date the employee joined", "ملازمت شروع کرنے کی تاریخ"),
    "employee.leaving_date": _t("Date the employee left", "ملازمت چھوڑنے کی تاریخ"),
    "employee.linked_user_id": _t("App login of this employee", "اس ملازم کا ایپ لاگ اِن"),
    "loom.loom_type": _t("Kind of loom", "لوم کی قسم"),
    "loom.width_in": _t("Widest cloth the loom can weave, in inches", "لوم زیادہ سے زیادہ کتنے انچ چوڑا بُن سکتا ہے"),
    "loom.double_beam": _t("Tick if the loom runs two beams", "لوم پر دو بیم چلتے ہوں تو نشان لگائیں"),
    "loom.double_beam_text": _t("Whether the loom runs two beams", "کیا لوم پر دو بیم چلتے ہیں"),
    "loom.rpm": _t("Picks the loom throws per minute", "لوم ایک منٹ میں کتنے پک ڈالتا ہے"),
    "loom.hall": _t("Hall or shed where the loom stands", "لوم کس ہال یا شیڈ میں ہے"),
    "loom.weavers": _t("Usual weaver of each shift", "ہر شفٹ کا معمول کا کاریگر"),
    "loom.weaver_names": _t("Names of the usual weavers", "معمول کے کاریگروں کے نام"),
    "loom.default_weaver_id": _t(
        "Old single weaver setting; use Weavers by Shift", "پرانی ایک کاریگر والی ترتیب؛ شفٹ وار کاریگر استعمال کریں"
    ),
    "loom.efficiency_target": _t("Efficiency we aim for on this loom", "اس لوم کا ہدف ایفیشنسی"),
    "process_type.name": _t(
        "Name of the work done outside or in-house, such as Printing",
        "کام کا نام، جیسے پرنٹنگ",
    ),
    "process_type.input_stages": _t(
        "Kinds of cloth that may be sent for this work",
        "اس کام کے لیے کس حالت کا کپڑا بھیجا جا سکتا ہے",
    ),
    "process_type.output_stage": _t(
        "What the cloth becomes after this work",
        "اس کام کے بعد کپڑا کس حالت میں آتا ہے",
    ),
    "process_type.output_unit": _t(
        "Unit in which the finished goods come back",
        "تیار مال کس اکائی میں واپس آتا ہے",
    ),
    "process_type.allowed_loss_pct": _t(
        "Loss that is accepted, as a percentage of what was sent",
        "بھیجے گئے مال کے مقابلے میں قابل قبول کمی، فیصد",
    ),
    "process_type.normal_days": _t(
        "Days the work normally takes",
        "کام میں عام طور پر لگنے والے دن",
    ),
    "process_type.charge_basis": _t(
        "How the processor charges for the work",
        "پروسیسر کام کی اجرت کس حساب سے لیتا ہے",
    ),
    "process_type.bill_on": _t(
        "Whether a bill is made when cloth is sent or when it comes back",
        "بل مال بھیجتے وقت بنے یا واپس آنے پر",
    ),
    "design.design_no": _t(
        "Design or print number",
        "ڈیزائن یا پرنٹ نمبر",
    ),
    "design.name": _t(
        "Name of the design",
        "ڈیزائن کا نام",
    ),
    "design.process_type_id": _t(
        "Work this design belongs to",
        "یہ ڈیزائن کس کام سے متعلق ہے",
    ),
    "design.colour_ways": _t(
        "Colours this design is made in, one per line",
        "ڈیزائن کن رنگوں میں بنتا ہے، ہر سطر میں ایک",
    ),
    "design.standard_rate": _t(
        "Usual rate for this design",
        "اس ڈیزائن کا معمول کا ریٹ",
    ),
    "packing_spec.name": _t(
        "Name of this way of packing",
        "پیکنگ کے اس طریقے کا نام",
    ),
    "packing_spec.piece_length_m": _t(
        "Length of one packed piece in meters",
        "ایک پیک شدہ پیس کی لمبائی، میٹر میں",
    ),
    "packing_spec.pieces_per_pack": _t(
        "Pieces in one pack",
        "ایک پیک میں پیس کی تعداد",
    ),
    "packing_spec.packs_per_carton": _t(
        "Packs in one carton",
        "ایک کارٹن میں پیک کی تعداد",
    ),
    "packing_spec.material_cost_per_piece": _t(
        "Cost of packing material used on one piece",
        "ایک پیس پر لگنے والے پیکنگ سامان کی لاگت",
    ),
    "expense_head.name": _t("Name of the expense head", "خرچ کی مد کا نام"),
    "expense_head.cost_group": _t("Fixed or variable cost", "مقررہ یا بدلنے والا خرچ"),
    "expense_head.include_in_cost": _t("Count this expense in cost per meter", "یہ خرچ فی میٹر لاگت میں شامل کریں"),
    "account.name": _t("Name of the cash or bank account", "نقد یا بینک کھاتے کا نام"),
    "account.type": _t("Cash or bank", "نقد یا بینک"),
    "account.bank": _t("Bank name", "بینک کا نام"),
    "account.account_no": _t("Bank account number", "بینک اکاؤنٹ نمبر"),
    "account.iban": _t("International bank account number (IBAN)", "بین الاقوامی اکاؤنٹ نمبر (آئی بی اے این)"),
    "account.opening_balance": _t("Money in the account at the start", "شروع میں کھاتے میں موجود رقم"),
    "list_item.kind": _t("Which list this item belongs to", "یہ کس فہرست کا حصہ ہے"),
    "list_item.code": _t("Short code", "مختصر کوڈ"),
    "list_item.hours": _t("Length of the shift in hours", "شفٹ کے گھنٹے"),
    "list_item.sale_rate_pct": _t(
        "Grade's sale price as a percentage of grade A", "گریڈ اے کے مقابلے میں فروخت ریٹ، فیصد"
    ),
    "list_item.lot_no_required": _t(
        "Yarn types only: a Bora Entry line of this type cannot be saved without a Lot Number",
        "اس قسم کے دھاگے کی بورا انٹری میں لاٹ نمبر لازمی ہے",
    ),
    "list_item.disposal_action": _t("Usual way to dispose of this waste", "اس ویسٹ کو نمٹانے کا معمول کا طریقہ"),
    "yarn_stock.opening": _t("Pounds brought in by Opening Stock", "ابتدائی اسٹاک سے آئے پاؤنڈ"),
    "yarn_stock.received": _t("Pounds received into this lot", "اس لاٹ میں آئے ہوئے پاؤنڈ"),
    "yarn_stock.sent": _t("Pounds sent to sizing", "سائزنگ کو بھیجے گئے پاؤنڈ"),
    "yarn_stock.returned": _t("Pounds sizing sent back", "سائزنگ سے واپس آئے پاؤنڈ"),
    "yarn_stock.issued": _t("Pounds given to looms", "لومز کو دیے گئے پاؤنڈ"),
    "yarn_stock.balance": _t("Pounds now in stock", "اس وقت اسٹاک میں پاؤنڈ", "Sum of stock movements"),
    "yarn_stock.rate_per_lb": _t("Cost of one Pound of this lot", "اس لاٹ کے ایک پاؤنڈ کی لاگت"),
    "yarn_stock.value": _t("Value of the balance", "بقایا اسٹاک کی قیمت", "Balance Pounds × rate per Pound"),
    "beam_stock.lot_no": _t("Yarn lot(s) used in the beam", "بیم میں استعمال ہوئے دھاگے کے لاٹ"),
    "beam_stock.sizing_output": _t("Entry that brought the beam in", "جس اندراج سے بیم آیا"),
    "beam_stock.status": _t("Where the beam is: in store, on loom or finished", "بیم کہاں ہے: گودام، لوم پر یا ختم"),
    "beam_stock.meters_left": _t(
        "Tana still on the beam, in meters", "بیم پر باقی تانا، میٹر", "Beam Length − meters woven × (1 + Tana Crimp)"
    ),
    "beam_stock.expected_cloth": _t(
        "Cloth the remaining tana should give", "باقی تانے سے متوقع کپڑا", "Tana left ÷ (1 + Tana Crimp)"
    ),
    "beam_stock.beam_cost": _t("Cost of the beam", "بیم کی لاگت", "From the monthly cost sheet"),
    "grey_cloth_stock.thans": _t("Number of thans in stock", "اسٹاک میں تھانوں کی تعداد"),
    "grey_cloth_stock.meters": _t("Meters in stock", "اسٹاک میں میٹر"),
    "grey_cloth_stock.value": _t("Value of this cloth", "اس کپڑے کی قیمت", "From the monthly cost sheet"),
    "grey_cloth_stock.doffed_on": _t("Date the than was cut from the loom", "تھان لوم سے اترنے کی تاریخ"),
    "grey_cloth_stock.status": _t("Whether the than is still in stock", "تھان ابھی اسٹاک میں ہے یا نہیں"),
    "waste_stock.label": _t("Type of waste", "ویسٹ کی قسم"),
    "waste_stock.in_lbs": _t("Pounds that came into waste", "ویسٹ میں آئے پاؤنڈ"),
    "waste_stock.sold": _t("Pounds sold", "بیچے گئے پاؤنڈ"),
    "waste_stock.balance": _t("Pounds of waste now held", "اس وقت موجود ویسٹ، پاؤنڈ", "Sum of stock movements"),
    "movement_history.place": _t("Store or stage that changed", "جس گودام یا مرحلے میں تبدیلی ہوئی"),
    "movement_history.item": _t("Lot, beam or than that moved", "لاٹ، بیم یا تھان جو منتقل ہوا"),
    "movement_history.quantity": _t("Plus came in, minus went out", "جمع آمد ہے، منفی اخراج"),
    "movement_history.unit": _t("Unit of the quantity", "مقدار کی اکائی"),
    "movement_history.source": _t("Kind of entry that moved it", "کس قسم کے اندراج سے منتقلی ہوئی"),
    "movement_history.reference": _t("Number of that entry", "اس اندراج کا نمبر"),
    "movement_history.user": _t("User who made the entry", "اندراج کرنے والا صارف"),
    "payables.bill_date": _t("Date of the bill", "بل کی تاریخ"),
    "payables.total": _t("Amount of the bill", "بل کی رقم"),
    "payables.paid": _t("Already paid on this bill", "اس بل پر ادا شدہ رقم"),
    "payables.balance": _t("Still to pay", "باقی ادا کرنی ہے", "Bill total − payments set against it"),
    "payables.days_overdue": _t("Days past the due date", "آخری تاریخ کے بعد کے دن"),
    "payables.status": _t(
        "Whether the bill is unpaid, partly paid or paid", "بل باقی ہے، کچھ ادا ہوا ہے یا پورا ادا ہو چکا"
    ),
    "doffing.split_method": _t(
        "How the than is shared between weavers",
        "تھان کاریگروں میں کیسے بانٹا جائے",
        "By shift meters since the last doff, equal, or typed %",
    ),
    "doffing.shares": _t(
        "Each worker's share of this than, in percent", "اس تھان میں ہر کاریگر کا حصہ، فیصد میں", "Must add up to 100%"
    ),
    "doffing.split_text": _t("Shares used for this than", "اس تھان کے لیے استعمال ہونے والے حصے"),
    "doffing.split_reason": _t("Why a worker's share is 0", "کسی کاریگر کا حصہ 0 کیوں ہے"),
    "doffing.employee_id": _t("Worker who shares in this than", "اس تھان میں حصہ دار کاریگر"),
    "doffing.pct": _t("Share of the than, in percent", "تھان میں حصہ، فیصد"),
    "earning_adjustment.employee_id": _t("Worker whose earnings are corrected", "جس کاریگر کی کمائی درست کی جا رہی ہے"),
    "earning_adjustment.amount": _t("Rupees added (+) or taken back (−)", "رقم جو بڑھائی (+) یا گھٹائی (−) جائے"),
    "earning_adjustment.adjust_reason": _t("Why the earning is adjusted", "کمائی میں تبدیلی کی وجہ"),
    "earning_adjustment.linked_id": _t("Entry this adjustment is about, if any", "یہ تبدیلی جس اندراج سے متعلق ہے"),
    "salary_sheet.month": _t(
        "Month the salary is for",
        "تنخواہ کس مہینے کی ہے",
    ),
    "salary_sheet.employee_id": _t(
        "Salary worker of this row",
        "اس قطار کا تنخواہ دار کارکن",
    ),
    "salary_sheet.monthly_salary": _t(
        "Salary valid in the month, pro-rata if it changed",
        "اس مہینے کی تنخواہ، بیچ میں بدلی ہو تو دنوں کے حساب سے",
        "Average salary of the days on salary",
    ),
    "salary_sheet.working_days": _t(
        "Days in a full month of salary",
        "پوری تنخواہ کے لیے مہینے کے دن",
        "From the worker or Settings",
    ),
    "salary_sheet.days_present": _t(
        "Days worked; from Attendance, or typed",
        "کام کے دن؛ حاضری سے یا خود لکھیں",
    ),
    "salary_sheet.earned_salary": _t(
        "Salary earned for the days present",
        "حاضری کے دنوں کی کمائی ہوئی تنخواہ",
        "Monthly Salary × Days Present ÷ Working Days",
    ),
    "salary_sheet.ot_hours": _t(
        "Overtime hours of the month",
        "مہینے کے اوور ٹائم گھنٹے",
    ),
    "salary_sheet.ot_factor": _t(
        "Multiplies the hourly rate for overtime",
        "اوور ٹائم کے لیے فی گھنٹہ ریٹ اس سے ضرب ہوتا ہے",
        "From the worker or Settings",
    ),
    "salary_sheet.ot_amount": _t(
        "Money for overtime",
        "اوور ٹائم کی رقم",
        "Hours × (Salary ÷ Working Days ÷ 8) × OT factor",
    ),
    "salary_sheet.bonus": _t(
        "Extra amount given this month",
        "اس مہینے دی گئی اضافی رقم",
    ),
    "salary_sheet.gross": _t(
        "Everything earned this month; posted to the Worker Ledger",
        "اس مہینے کی کل کمائی؛ کارکن کے کھاتے میں جاتی ہے",
        "Earned + Overtime + Bonus",
    ),
    "salary_sheet.advance_outstanding": _t(
        "Advances and loans still receivable",
        "ابھی باقی ایڈوانس اور قرض",
        "Σ advance − recovered − written off",
    ),
    "salary_sheet.advance_deduction": _t(
        "Advance taken back from this salary; follows the recovery plan unless typed",
        "اس تنخواہ سے کاٹا گیا ایڈوانس؛ خود نہ لکھیں تو واپسی کے طریقے کے مطابق",
    ),
    "salary_sheet.other_deduction": _t(
        "Any other amount cut, with a reason",
        "کوئی اور کٹوتی، وجہ کے ساتھ",
    ),
    "salary_sheet.deduction_reason": _t(
        "Why the other amount is cut",
        "دوسری کٹوتی کی وجہ",
    ),
    "salary_sheet.net": _t(
        "Salary to hand over",
        "ادا کرنے والی تنخواہ",
        "Gross − Advance Deduction − Other Deduction",
    ),
    "salary_sheet.total_gross": _t(
        "Gross of all rows",
        "تمام قطاروں کی کل کمائی",
        "Σ Gross",
    ),
    "salary_sheet.total_net": _t(
        "Net salary of all rows",
        "تمام قطاروں کی خالص تنخواہ",
        "Σ Net Salary",
    ),
    "contract_sheet.period_from": _t(
        "First day of the pay period",
        "ادائیگی کی مدت کا پہلا دن",
    ),
    "contract_sheet.period_to": _t(
        "Last day of the pay period",
        "ادائیگی کی مدت کا آخری دن",
        "Not after the sheet date",
    ),
    "contract_sheet.employee_id": _t(
        "Contract worker of this row",
        "اس قطار کا ٹھیکے والا کارکن",
    ),
    "contract_sheet.detail": _t(
        "Cloth woven by quality and grade, beams and days of the period",
        "اس مدت میں کوالٹی اور گریڈ کے حساب سے کپڑا، بیم اور دن",
    ),
    "contract_sheet.earnings": _t(
        "Earned in the period",
        "اس مدت کی کمائی",
        "Σ earning lines",
    ),
    "contract_sheet.adjustments": _t(
        "Corrections and bonuses of the period, + or −",
        "اس مدت کی درستیاں اور بونس، + یا −",
    ),
    "contract_sheet.earlier": _t(
        "Payable from before, less anything already paid",
        "پہلے کا باقی، جو ادا ہو چکا وہ کم کر کے",
    ),
    "contract_sheet.advance_outstanding": _t(
        "Advances and loans still receivable",
        "ابھی باقی ایڈوانس اور قرض",
        "Σ advance − recovered − written off",
    ),
    "contract_sheet.advance_deduction": _t(
        "Advance taken back now; follows the recovery plan unless typed",
        "ابھی کاٹا جانے والا ایڈوانس؛ خود نہ لکھیں تو واپسی کے طریقے کے مطابق",
    ),
    "contract_sheet.other_deduction": _t(
        "Any other amount cut, with a reason",
        "کوئی اور کٹوتی، وجہ کے ساتھ",
    ),
    "contract_sheet.deduction_reason": _t(
        "Why the other amount is cut",
        "دوسری کٹوتی کی وجہ",
    ),
    "contract_sheet.net": _t(
        "Payable to the worker after deductions",
        "کٹوتی کے بعد کارکن کی رقم",
        "Earnings + Adjustments + Earlier − Deductions",
    ),
    "contract_sheet.pay_now": _t(
        "Money to hand over now",
        "ابھی دینے والی رقم",
        "Not above Net Payable",
    ),
    "contract_sheet.carry": _t(
        "Left for later",
        "بعد کے لیے باقی",
        "Net Payable − Pay Now",
    ),
    "contract_sheet.total_earnings": _t(
        "Earnings of all rows",
        "تمام قطاروں کی کمائی",
        "Σ Earnings",
    ),
    "contract_sheet.total_net": _t(
        "Net payable of all rows",
        "تمام قطاروں کی قابلِ ادائیگی رقم",
        "Σ Net Payable",
    ),
    "contract_sheet.total_pay_now": _t(
        "Money to hand over for the sheet",
        "پوری شیٹ کی ادا کرنے والی رقم",
        "Σ Pay Now",
    ),
    "attendance.employee_id": _t(
        "Worker whose attendance this is",
        "جس کاریگر کی حاضری ہے",
    ),
    "attendance.attendance_status": _t(
        "Present, absent, leave, half day or holiday",
        "حاضر، غیر حاضر، رخصت، آدھا دن یا چھٹی",
    ),
    "attendance.in_time": _t(
        "Time the worker came in (optional)",
        "کاریگر کے آنے کا وقت (اختیاری)",
    ),
    "attendance.out_time": _t(
        "Time the worker left (optional)",
        "کاریگر کے جانے کا وقت (اختیاری)",
    ),
    "attendance.ot_hours": _t(
        "Overtime hours worked that day",
        "اس دن کے اوور ٹائم گھنٹے",
    ),
    "advance.employee_id": _t(
        "Worker who receives the money",
        "جس کاریگر کو رقم دی جا رہی ہے",
    ),
    "advance.advance_type": _t(
        "Advance against coming pay, or a larger loan repaid in instalments",
        "آنے والی اجرت کے بدلے ایڈوانس، یا قسطوں میں واپس ہونے والا قرض",
    ),
    "advance.amount": _t(
        "Money given",
        "دی گئی رقم",
    ),
    "advance.paid_from": _t(
        "Cash or bank account the money leaves",
        "کیش یا بینک کھاتہ جس سے رقم نکلتی ہے",
    ),
    "advance.recovery_plan": _t(
        "How the money is taken back from pay",
        "رقم اجرت سے کیسے واپس لی جائے گی",
    ),
    "advance.instalment": _t(
        "Amount taken back at each pay",
        "ہر ادائیگی پر واپس لی جانے والی رقم",
    ),
    "advance.notes": _t(
        "Why the money was given",
        "رقم دینے کی وجہ",
    ),
    "advance.recovered": _t(
        "Already taken back from pay",
        "اجرت سے واپس لی جا چکی رقم",
    ),
    "advance.outstanding": _t(
        "Still receivable from the worker",
        "کاریگر کے ذمے باقی رقم",
    ),
    "advance_write_off.advance_id": _t(
        "Advance that will not be recovered",
        "وہ ایڈوانس جو وصول نہیں ہوگا",
    ),
    "advance_write_off.write_off_reason": _t(
        "Why it is written off",
        "معاف کرنے کی وجہ",
    ),
    "advance_write_off.advance_no": _t(
        "Number of the advance",
        "ایڈوانس کا نمبر",
    ),
    "advance_write_off.employee_id": _t(
        "Worker it was receivable from",
        "جس کاریگر کے ذمے تھا",
    ),
    "advance_write_off.amount": _t(
        "Money written off",
        "معاف کی گئی رقم",
    ),
    "advance_write_off.expense_head": _t(
        "Expense head the loss goes to",
        "خرچے کی مد جس میں نقصان جاتا ہے",
    ),
    "final_settlement.employee_id": _t("Worker who is leaving", "جانے والا کاریگر"),
    "final_settlement.paid_from": _t(
        "Account the money is paid from or received into",
        "جس کھاتے سے رقم دی یا جمع ہو گی",
    ),
    "final_settlement.notes": _t("Note on the settlement", "حساب سے متعلق نوٹ"),
    "final_settlement.month": _t("Salary month settled", "جس مہینے کی تنخواہ کا حساب ہوا"),
    "final_settlement.working_days": _t("Working days of a month", "مہینے کے کام کے دن"),
    "final_settlement.days_present": _t("Days worked up to the leaving date", "جانے کی تاریخ تک کام کے دن"),
    "final_settlement.ot_hours": _t("Overtime hours not yet paid", "اوور ٹائم کے گھنٹے جن کی ادائیگی باقی ہے"),
    "final_settlement.deduction_reason": _t("Why money is deducted", "کٹوتی کی وجہ"),
    "final_settlement.write_off": _t(
        "Owner writes off what is still receivable from the worker", "کاریگر کا باقی قرض مالک معاف کرے"
    ),
    "final_settlement.write_off_reason": _t("Why it is written off", "معاف کرنے کی وجہ"),
    "final_settlement.monthly_salary": _t("Salary of a full month", "پورے مہینے کی تنخواہ"),
    "final_settlement.earned_salary": _t("Salary up to the leaving date", "جانے کی تاریخ تک کی تنخواہ"),
    "final_settlement.ot_amount": _t("Money for the overtime", "اوور ٹائم کی رقم"),
    "final_settlement.bonus": _t("Extra money given on leaving", "جاتے وقت دی جانے والی اضافی رقم"),
    "final_settlement.gross": _t("Salary, overtime and bonus together", "تنخواہ، اوور ٹائم اور بونس ملا کر"),
    "final_settlement.other_deduction": _t("Money taken off, with a reason", "وجہ کے ساتھ کاٹی گئی رقم"),
    "final_settlement.balance_before": _t(
        "Ledger balance before this entry; minus = receivable from worker",
        "اس اندراج سے پہلے کھاتے کا بقایا؛ منفی = کاریگر دیندار",
    ),
    "final_settlement.advance_outstanding": _t("Advances not yet recovered", "پیشگی جو ابھی واپس نہیں ہوئی"),
    "final_settlement.amount": _t("Money paid to the worker now", "اب کاریگر کو دی جانے والی رقم"),
    "final_settlement.received": _t("Cash the worker pays back", "کاریگر جو رقم نقد واپس کرے"),
    "final_settlement.written_off_amount": _t("Money forgiven", "معاف کی گئی رقم"),
    "final_settlement.expense_head": _t("Expense head that carries a write-off", "معافی کی رقم کا خرچ کھاتہ"),
    "final_settlement.balance_after": _t("Balance left after settling; 0 = closed", "حساب کے بعد بقایا؛ 0 = حساب ختم"),
    "worker_ledger.date": _t("Date of the line", "اندراج کی تاریخ"),
    "worker_ledger.type": _t("Earned, advance, paid and so on", "کمائی، پیشگی، ادائیگی وغیرہ"),
    "worker_ledger.reference": _t("Number of the entry; click to open it", "اندراج کا نمبر؛ کھولنے کے لیے کلک کریں"),
    "worker_ledger.description": _t("What the line is for", "رقم کس چیز کی ہے"),
    "worker_ledger.earned": _t("Money added for the worker", "کاریگر کے حق میں رقم"),
    "worker_ledger.paid": _t("Money given to or taken from the worker", "کاریگر کو دی گئی یا کاٹی گئی رقم"),
    "worker_ledger.balance": _t("Running balance", "چلتا ہوا بقایا"),
    "worker_ledger.dr_cr": _t("Receivable or payable", "کون کس کا دیندار ہے"),
    "pay_worker.employee_id": _t(
        "Worker being paid",
        "جس کاریگر کو ادائیگی ہو رہی ہے",
    ),
    "pay_worker.paid_from": _t(
        "Cash or bank account the money leaves",
        "نقد یا بینک کھاتہ جس سے رقم جاتی ہے",
    ),
    "pay_worker.amount": _t(
        "Money handed over. Blank = the whole net payable. Less: the rest stays payable. More: kept as advance",
        "دی جانے والی رقم۔ خالی = پوری واجب رقم۔ کم دیں تو باقی واجب رہے گا، زیادہ دیں تو ایڈوانس بنے گا",
    ),
    "pay_worker.other_deduction": _t(
        "Taken off before paying, with a reason",
        "ادائیگی سے پہلے وجہ کے ساتھ کاٹی گئی رقم",
    ),
    "pay_worker.deduction_reason": _t(
        "Why it is deducted",
        "کٹوتی کی وجہ",
    ),
    "pay_worker.notes": _t(
        "Anything to remember about this payment",
        "اس ادائیگی کے بارے میں یادداشت",
    ),
    "pay_worker.sheet_id": _t(
        "Pay sheet paid first, if any",
        "وہ تنخواہ شیٹ جس کی ادائیگی پہلے ہو",
    ),
    "pay_worker.unpaid": _t(
        "Earned and not yet paid, before advances are taken off",
        "کمائی ہوئی مگر ابھی نہ دی گئی رقم، ایڈوانس کاٹنے سے پہلے",
    ),
    "pay_worker.advance_outstanding": _t(
        "Advances and loans not yet recovered",
        "ایڈوانس اور قرض جو ابھی وصول نہیں ہوئے",
    ),
    "pay_worker.net_payable": _t(
        "Payable to the worker now; nothing if receivable",
        "ابھی کاریگر کو واجب رقم؛ اگر وہ مقروض ہو تو صفر",
    ),
    "pay_worker.advance_recovered": _t(
        "Advances this payment takes back, oldest first",
        "اس ادائیگی سے وصول ہونے والے ایڈوانس، پرانے پہلے",
    ),
    "pay_worker.new_advance": _t(
        "Paid above what was unpaid: becomes a new advance",
        "واجب سے زیادہ دی گئی رقم: نیا ایڈوانس بنتا ہے",
    ),
    "pay_worker.balance_after": _t(
        "Worker's balance after this payment; minus = receivable from the worker",
        "ادائیگی کے بعد کاریگر کا حساب؛ منفی = کاریگر مقروض",
    ),
    "worker_earning.paid_on": _t(
        "Payment that covered this earning, oldest earnings first",
        "کس ادائیگی سے یہ کمائی ادا ہوئی، پرانی کمائی پہلے",
    ),
    "worker_earning.entry_date": _t("Date the money was earned", "کمائی کی تاریخ"),
    "worker_earning.employee_id": _t("Worker who earned it", "کمانے والا کاریگر"),
    "worker_earning.source": _t("Entry the earning came from", "کمائی کس اندراج سے آئی"),
    "worker_earning.quality_id": _t("Cloth quality of the work", "کام کے کپڑے کی کوالٹی"),
    "worker_earning.grade": _t("Grade of the than", "تھان کا گریڈ"),
    "worker_earning.quantity": _t("Meters, beams or days paid for", "جتنے میٹر، بیم یا دن کی اجرت"),
    "worker_earning.rate": _t("Rate used when it was earned", "کمائی کے وقت لگنے والا ریٹ"),
    "worker_earning.amount": _t("Rupees earned or adjusted", "کمائی یا تبدیلی کی رقم", "Than meters × share × rate"),
}

_FINANCE = {  # Phase 8
    "purchase_bill.party_id": _t("Supplier of the bill", "بل دینے والا سپلائر"),
    "purchase_bill.for_month": _t("Month whose cost this belongs to", "یہ خرچ کس مہینے کی لاگت میں آئے گا"),
    "purchase_bill.supplier_invoice_no": _t("Supplier's own bill number", "سپلائر کے بل کا نمبر"),
    "purchase_bill.head_id": _t("Expense head", "خرچ کی مد"),
    "purchase_bill.description": _t("What was bought", "کیا خریدا گیا"),
    "purchase_bill.amount": _t("Money of this entry", "اس اندراج کی رقم"),
    "purchase_bill.credit_days": _t("Days allowed to pay", "ادائیگی کے دن"),
    "purchase_bill.due_date": _t("Date plus credit days", "تاریخ جمع ادھار کے دن"),
    "receipt.party_id": _t("Party who pays", "رقم دینے والی پارٹی"),
    "receipt.amount": _t("Money of this entry", "اس اندراج کی رقم"),
    "receipt.account_id": _t("Account the money goes into", "رقم کس کھاتے میں آئی"),
    "receipt.mode": _t("Cash, bank transfer, cheque or online", "نقد، بینک ٹرانسفر، چیک یا آن لائن"),
    "receipt.cheque_no": _t("Number printed on the cheque", "چیک پر لکھا نمبر"),
    "receipt.cheque_date": _t("Date written on the cheque", "چیک پر لکھی تاریخ"),
    "receipt.cheque_bank": _t("Bank of the cheque", "چیک کا بینک"),
    "receipt.reference": _t("Bank or slip reference", "بینک یا رسید کا حوالہ"),
    "receipt.notes": _t("Notes", "نوٹ"),
    "receipt.allocated": _t("Part set against this invoice", "وہ حصہ جو اس بل میں لگا"),
    "receipt.advance": _t("Money kept as advance", "ایڈوانس رکھی گئی رقم"),
    "receipt.bill_no": _t("Invoice number", "بل نمبر"),
    "receipt.bill_date": _t("Date of the invoice", "بل کی تاریخ"),
    "receipt.balance": _t("Still unpaid", "باقی رقم"),
    "cheque_status.cheque_id": _t("The cheque", "چیک"),
    "cheque_status.status": _t("What happened to the cheque", "چیک کا کیا ہوا"),
    "cheque_status.account_id": _t("Account it was deposited to", "کس کھاتے میں جمع ہوا"),
    "cheque_status.bounce_charge": _t("Charge for a bounced cheque", "باؤنس چیک کا چارج"),
    "cheque_status.notes": _t("Notes", "نوٹ"),
    "cheque_status.cheque_no": _t("Cheque number", "چیک نمبر"),
    "cheque_status.amount": _t("Cheque amount", "چیک کی رقم"),
    "cheque_status.party_id": _t("Party of the cheque", "چیک والی پارٹی"),
    "ledger_entry.party_id": _t("The party", "پارٹی"),
    "ledger_entry.side": _t(
        "Debit raises the receivable, credit lowers it", "ڈیبٹ سے ان کا ادھار بڑھتا ہے، کریڈٹ سے گھٹتا ہے"
    ),
    "ledger_entry.amount": _t("Money of this entry", "اس اندراج کی رقم"),
    "ledger_entry.entry_reason": _t("Why the correction is made", "تصحیح کی وجہ"),
    "account_transfer.account_id": _t("Account the money leaves", "جس کھاتے سے رقم نکلی"),
    "account_transfer.to_account_id": _t("Account the money enters", "جس کھاتے میں رقم گئی"),
    "account_transfer.amount": _t("Money of this entry", "اس اندراج کی رقم"),
    "account_transfer.notes": _t("Notes", "نوٹ"),
    "cash_closing.account_id": _t("Account being counted", "جس کھاتے کی گنتی ہو رہی ہے"),
    "cash_closing.counted": _t("Cash actually counted", "گنی گئی نقد رقم"),
    "cash_closing.notes": _t("Notes", "نوٹ"),
    "cash_closing.expected": _t("Balance the books show", "کھاتے کے مطابق بقایا"),
    "cash_closing.difference": _t("Counted minus expected", "گنتی اور کھاتے کا فرق"),
    "expense.head_id": _t("Expense head", "خرچ کی مد"),
    "expense.for_month": _t("Month whose cost this belongs to", "یہ خرچ کس مہینے کی لاگت میں آئے گا"),
    "expense.description": _t("What it was for", "خرچ کس چیز کا ہے"),
    "expense.paid_to": _t("Who was paid", "رقم کس کو دی"),
    "expense.amount": _t("Money of this entry", "اس اندراج کی رقم"),
    "expense.paid_from": _t("Account that pays; blank means on credit", "ادائیگی کس کھاتے سے؛ خالی = ادھار"),
    "expense.party_id": _t("Party the amount is payable to, when on credit", "ادھار کی صورت میں پارٹی"),
    "expense.credit_days": _t("Days allowed to pay", "ادائیگی کے دن"),
    "expense.due_date": _t("Date plus credit days", "تاریخ جمع ادھار کے دن"),
    "expense.loom_id": _t("Loom the cost is for", "کس لوم کا خرچ"),
    "month_lock.month": _t("Month to lock or unlock", "لاک یا ان لاک کرنے کا مہینہ"),
    "month_lock.locked": _t("Ticked = no more changes in the month", "نشان = مہینے میں کوئی تبدیلی نہیں"),
    "month_lock.cost_per_meter": _t("Grey cost per meter at the lock", "لاک کے وقت کورے کپڑے کی فی میٹر لاگت"),
    "month_lock.notes": _t("Notes", "نوٹ"),
    "receivables.bill_no": _t("Invoice number", "بل نمبر"),
    "receivables.party_name": _t("Party", "پارٹی"),
    "receivables.bill_date": _t("Date of the invoice", "بل کی تاریخ"),
    "receivables.due_date": _t("Last day to pay", "ادائیگی کی آخری تاریخ"),
    "receivables.total": _t("Invoice total", "بل کی کل رقم"),
    "receivables.received": _t("Money received", "وصول شدہ رقم"),
    "receivables.balance": _t("Still unpaid", "باقی رقم"),
    "receivables.days_overdue": _t("Days past the due date", "آخری تاریخ کے بعد دن"),
    "receivables.status": _t("Paid, partly paid or unpaid", "ادا، جزوی یا باقی"),
    "receivables.credit_limit": _t("Highest receivable allowed", "کریڈٹ حد"),
    "receivables.limit_used": _t("Share of the limit used", "حد کا استعمال شدہ حصہ"),
    "party_ledger.date": _t("Date of the line", "اندراج کی تاریخ"),
    "party_ledger.type": _t("Kind of line", "اندراج کی قسم"),
    "party_ledger.reference": _t("Number of the entry", "اندراج کا نمبر"),
    "party_ledger.description": _t("What the line is for", "رقم کس چیز کی ہے"),
    "party_ledger.debit": _t("Receivable goes up, or we paid", "ڈیبٹ"),
    "party_ledger.credit": _t("Payable goes up, or they paid", "کریڈٹ"),
    "party_ledger.balance": _t("Running balance", "چلتا ہوا بقایا"),
    "party_ledger.dr_cr": _t("Receivable or payable", "کون کس کا دیندار ہے"),
    "cash_book.date": _t("Date of the line", "اندراج کی تاریخ"),
    "cash_book.source": _t("Payment, receipt, expense and so on", "ادائیگی، وصولی، خرچ وغیرہ"),
    "cash_book.reference": _t("Number of the entry", "اندراج کا نمبر"),
    "cash_book.party_head": _t("Party, head or worker", "پارٹی، مد یا کاریگر"),
    "cash_book.money_in": _t("Money received", "آئی ہوئی رقم"),
    "cash_book.money_out": _t("Money paid", "گئی ہوئی رقم"),
    "cash_book.balance": _t("Balance after the line", "اس کے بعد بقایا"),
    "cheque_register.cheque_no": _t("Number on the cheque", "چیک نمبر"),
    "cheque_register.direction": _t("Received or issued", "وصول شدہ یا جاری کردہ"),
    "cheque_register.party_name": _t("Party", "پارٹی"),
    "cheque_register.bank": _t("Bank", "بینک"),
    "cheque_register.amount": _t("Cheque amount", "چیک کی رقم"),
    "cheque_register.cheque_date": _t("Date on the cheque", "چیک کی تاریخ"),
    "cheque_register.status": _t("Where the cheque stands", "چیک کی حالت"),
    "cheque_register.status_date": _t("When the status was set", "حالت کب بدلی"),
    "cheque_register.deposited_to": _t("Account it went to", "کس کھاتے میں گیا"),
    "cheque_register.days_left": _t("Days to the cheque date", "چیک کی تاریخ میں باقی دن"),
    "cost_sheet.line": _t("Cost line", "لاگت کی مد"),
    "cost_sheet.amount": _t("Rupees of the month", "مہینے کی رقم"),
    "cost_sheet.per_meter": _t("Cost of one meter", "فی میٹر لاگت"),
    "cost_sheet.share": _t("Share of the total", "کل میں حصہ"),
}

_DASHBOARD = {  # Phase 10
    "dashboard.they_owe": _t(
        "Total receivable",
        "خریداروں سے وصول کرنا ہے",
    ),
    "dashboard.we_owe": _t(
        "Total payable to parties",
        "ہم نے پارٹیوں کو دینا ہے",
    ),
    "dashboard.due_this_week": _t(
        "Bills to pay in 7 days",
        "سات دن میں ادا ہونے والے بل",
    ),
    "dashboard.overdue_buyers": _t(
        "Invoices past their due date",
        "آخری تاریخ گزرے بل",
    ),
    "dashboard.cash_in_hand": _t(
        "Money in cash accounts",
        "نقد رقم",
    ),
    "dashboard.bank_balance": _t(
        "Money in banks and wallets",
        "بینک میں رقم",
    ),
    "dashboard.pending_cheques": _t(
        "Received cheques not cleared",
        "وصول شدہ چیک جو کلیئر نہیں ہوئے",
    ),
    "dashboard.over_limit": _t(
        "Buyers above their credit limit",
        "کریڈٹ حد سے اوپر خریدار",
    ),
    "dashboard.sales_month": _t(
        "Sales less returns this month",
        "اس مہینے کی فروخت",
    ),
    "dashboard.expenses_month": _t(
        "Expenses, salaries and contract earnings",
        "خرچ، تنخواہ اور ٹھیکے کی اجرت",
    ),
    "dashboard.meters_month": _t(
        "Meters doffed this month",
        "اس مہینے اتارے گئے میٹر",
    ),
    "dashboard.cost_per_meter": _t(
        "Rough cost of one meter so far",
        "اب تک فی میٹر لاگت",
    ),
    "dashboard.where_is": _t(
        "Cloth at each stage",
        "ہر مرحلے پر کپڑا",
    ),
    "dashboard.too_long": _t(
        "Cloth at processors beyond the alert days",
        "پروسیسر کے پاس زیادہ دن سے کپڑا",
    ),
    "dashboard.owed_workers": _t(
        "Net payable to workers",
        "کاریگروں کو دینا ہے",
    ),
    "dashboard.advances_out": _t(
        "Total receivable from workers",
        "کاریگروں سے وصول کرنا ہے",
    ),
    "dashboard.pending_boras": _t(
        "Yarn lots with stock",
        "دھاگے والی لاٹیں",
    ),
    "dashboard.pending_sizings": _t(
        "Sizing orders not fully back",
        "سائزنگ جو پوری واپس نہیں آئی",
    ),
    "dashboard.looms": _t(
        "Looms by status",
        "لوموں کی حالت",
    ),
    "dashboard.unsold": _t(
        "Cloth older than the set days",
        "پرانا نہ بکا کپڑا",
    ),
    "dashboard.awaiting_dispatch": _t(
        "Sold and not yet left",
        "بکا ہوا جو ابھی نہیں نکلا",
    ),
    "dashboard.pending_exits": _t(
        "Gatepasses not yet left",
        "گیٹ پاس جو ابھی نہیں نکلے",
    ),
    "dashboard.integrity_alerts": _t(
        "Balances that do not add up",
        "حساب جو نہیں ملتا",
    ),
    "dashboard.approvals": _t(
        "Requests waiting for approval",
        "منظوری کی منتظر درخواستیں",
    ),
    "dashboard.low_bags": _t(
        "Yarn types at or below their minimum bags",
        "دھاگے کی وہ اقسام جن کی بوریاں کم از کم حد پر یا اس سے کم ہیں",
    ),
}

_BY_NAME = {  # the same word on every screen that has the field
    "count": _COUNT, "lot_no": _LOT, "lot_id": _LOT, "beam_no": _BEAM, "beam_id": _BEAM, "ends": _ENDS,
    "than_no": _THAN, "than_id": _THAN, "bill_no": _BILL, "credit_days": _CREDIT, "credit_limit": _CREDIT,
}  # fmt: skip
_BY_KEY = {  # not by name: a Bora Entry's gatepass is inward, not a sale
    "bora_entry.bags": _BORA,
    "sizing_input.bags": _BORA,
    "job_work_delivery.gatepass_no": _GATEPASS,
    "waste_sale.gatepass_no": _GATEPASS,
    "doffing.measured_gsm": _GSM,
    "production.efficiency": _EFFICIENCY,
}

_NAMED = _WRITTEN | _BY_NAME
DEFAULTS: dict[str, HelpText] = (
    {key: _NAMED[name] for key in FIELDS if (name := key.split(".", 1)[1]) in _NAMED}
    | _WRITTEN_KEYS
    | _BY_KEY
    | _FINANCE
    | _DASHBOARD
    | {f"quality.{name}": text for name, text in _QUALITY.items()}
)


def missing(texts: Mapping[str, HelpText] = DEFAULTS, keys: Iterable[str] = FIELDS) -> dict[str, list[str]]:
    """Field keys without English or Urdu text, with the languages they lack (§4.4 rule 1, CC-73)."""
    out = {}
    for key in keys:
        text = texts.get(key, HelpText())
        lacking = [n for n, v in (("English", text.english), ("Urdu", text.urdu)) if not v.strip()]
        if lacking:
            out[key] = lacking
    return out
