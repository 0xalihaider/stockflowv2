"""The Feature Control switches (PRD Part 4 §4.3, Part 14 §10.4; ADR-0004 §1 and §3).

`default` is the v3 behaviour: the 16 PRD features are on, and every built v2 behaviour that v3 drops stays off
behind a legacy switch. The server seeds the same rows (supabase/migrations/20270121000000_feature_switch.sql);
a test keeps the two identical. A new switch needs an entry here and a new server migration.
"""

from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Switch:
    name: str
    parent: str | None = None  # switching the parent off switches this one off (§10.4)
    legacy: bool = False  # shown apart from the 16 PRD switches
    starts_off: bool = False
    description: str = ""
    description_ur: str = ""
    off_behaviour: str = ""

    @property
    def default(self) -> bool:
        return not (self.legacy or self.starts_off)


SWITCHES: dict[str, Switch] = {
    "waste_tracking": Switch("Waste tracking"),
    "dispatch_gatepass": Switch("Dispatch Gatepass"),
    "processing": Switch("Processing (printing / packing)"),
    "in_house_packing": Switch("In-house Packing", parent="processing"),
    "job_work": Switch("Job work"),
    "direct_beam_receipt": Switch("Direct Beam Receipt"),
    "contract_pay": Switch("Contract pay"),
    "attendance_register": Switch("Attendance register"),
    "daily_production": Switch("Daily Production entry"),
    "pick_counter": Switch("Pick counter"),
    "than_weight_check": Switch("Than weight / GSM check"),
    "cheques": Switch("Cheques"),
    "credit_limits": Switch("Credit limits"),
    "month_lock": Switch("Month lock"),
    "minimum_wage_check": Switch("Minimum wage check"),
    "multi_unit_packed": Switch("Multi-unit packed goods"),
    "weaving_checks": Switch("Weaving entry warnings"),
    "payment_authorization": Switch("Payment authorization", starts_off=True),
    "whatsapp_share": Switch("Send via WhatsApp"),
    "min_bag_alerts": Switch("Minimum bag stock alerts"),
    "legacy_gatepasses": Switch("Inward, sizing and hand-made gatepasses", legacy=True),
    "legacy_waste_sale": Switch("Waste Sale", legacy=True),
    "legacy_production_pay": Switch("Weaver pay from Daily Production", legacy=True),
    "legacy_b_grade": Switch("B-grade deduction", legacy=True),
    "legacy_bana_posting": Switch("Bana wastage at entry or at doffing", legacy=True),
    "legacy_client_beams": Switch("Client beams on Sizing Output", legacy=True),
}

# What the Feature Control page shows (§10.4). Kept here so the page holds no help text of its own.
_TEXT: dict[str, tuple[str, str, str]] = {
    "min_bag_alerts": (
        "The Owner sets a minimum number of bags for each yarn type; the app warns when stock reaches it.",
        "مالک ہر قسم کے دھاگے کے لیے بوریوں کی کم از کم تعداد مقرر کرتا ہے؛ اسٹاک وہاں پہنچے تو انتباہ ملتا ہے۔",
        "No warning, dashboard card or Minimum Bags button. The limits are kept.",
    ),
    "whatsapp_share": (
        "A saved Bora Entry can be sent on WhatsApp with a read-only link that expires. No money is shown.",
        "محفوظ شدہ بورا انٹری واٹس ایپ پر ایک محدود مدت کے صرف پڑھنے والے لنک کے ساتھ بھیجی جا سکتی ہے۔",
        "The button is not shown and no new link is made. Links already sent stop opening.",
    ),
    "weaving_checks": (
        "Asks before saving when one weaving step does not agree with another: loom width, beam ends and weight, "
        "weft yarn type, meters against stops, repairs or Daily Production, and unwoven beams.",
        "بُنائی کا ایک اندراج دوسرے سے نہ ملے تو محفوظ کرنے سے پہلے پوچھا جاتا ہے۔",
        "No question is asked.",
    ),
    "payment_authorization": (
        "Money is paid only against a printed invoice, signed by the owner and approved in the app.",
        "رقم صرف چھپی ہوئی، مالک کی دستخط شدہ اور ایپ میں منظور شدہ انوائس پر ادا ہوتی ہے۔",
        "Payments are saved without an invoice.",
    ),
    "waste_tracking": (
        "Waste goes into Waste Stock; you decide to sell, reuse, give away, write off or return it.",
        (
            "ویسٹ، ویسٹ اسٹاک میں جاتا ہے؛ آپ طے کرتے ہیں کہ اسے بیچنا، دوبارہ استعمال کرنا، دینا، رائٹ آف کرنا "
            "یا واپس کرنا ہے۔"
        ),
        (
            "Wastage is still calculated and recorded, then written off automatically at the same moment with "
            "reason “Waste tracking off”. No waste stock builds up. Existing waste stock stays visible until "
            "disposed."
        ),
    ),
    "dispatch_gatepass": (
        "Sold goods stay “Sold, awaiting dispatch” until a gatepass marks the vehicle as left.",
        "فروخت شدہ مال اس وقت تک “فروخت، روانگی باقی” رہتا ہے جب تک گیٹ پاس گاڑی کی روانگی درج نہ کرے۔",
        "Goods are treated as dispatched when the invoice is saved.",
    ),
    "processing": (
        "Processing module, with printed and packed stock and sales.",
        "پروسیسنگ ماڈیول، پرنٹ شدہ اور پیک شدہ اسٹاک اور فروخت کے ساتھ۔",
        "Only grey cloth sales.",
    ),
    "in_house_packing": (
        "One-step packing entry without a party.",
        "کسی پارٹی کے بغیر ایک ہی مرحلے میں پیکنگ کا اندراج۔",
        "Packing only through Send / Receive with a packing party.",
    ),
    "job_work": (
        "Weaving for clients: Owner field, Job Work Orders and Conversion Bills.",
        "گاہکوں کے لیے بُنائی: مالک کا خانہ، جاب ورک آرڈر اور کنورژن بل۔",
        "Owner is hidden and always “Own”.",
    ),
    "direct_beam_receipt": (
        "Beams received without a Sizing Input.",
        "سائزنگ ان پٹ کے بغیر بیم کی وصولی۔",
        "Beams only from Sizing Output.",
    ),
    "contract_pay": (
        "Rate Card, Contract Earnings and Contract Pay Sheet.",
        "ریٹ کارڈ، ٹھیکہ کمائی اور ٹھیکہ ادائیگی شیٹ۔",
        "Only salary workers.",
    ),
    "attendance_register": (
        "Daily present / absent for salary workers.",
        "تنخواہ دار کارکنوں کی روزانہ حاضری / غیر حاضری۔",
        "Days Present is typed on the Salary Sheet.",
    ),
    "daily_production": (
        "One row per loom per shift, with efficiency and bana issue per shift.",
        "ہر شفٹ میں ہر لوم کی ایک قطار، کارکردگی اور شفٹ وار بانا اجرا کے ساتھ۔",
        (
            "Doffing is the only production entry. Bana is issued with Bana Issue to Loom, efficiency reports "
            "are hidden, and contract earnings are split between shift weavers by manual % at doffing."
        ),
    ),
    "pick_counter": (
        "Meters can be calculated from the loom counter.",
        "میٹر لوم کے کاؤنٹر سے حساب کیے جا سکتے ہیں۔",
        "Meters are typed.",
    ),
    "than_weight_check": (
        "Weight and GSM fields at doffing.",
        "ڈافنگ کے وقت وزن اور جی ایس ایم کے خانے۔",
        "The fields are hidden.",
    ),
    "cheques": (
        "Cheque mode, Cheque Register and post-dated cheque tracking.",
        "چیک سے ادائیگی، چیک رجسٹر اور بعد کی تاریخ والے چیک کی نگرانی۔",
        "Cheque mode is hidden.",
    ),
    "credit_limits": (
        "Warn or block a sale above the party's credit limit.",
        "پارٹی کی ادھار حد سے زیادہ فروخت پر تنبیہ یا روک۔",
        "No credit check.",
    ),
    "month_lock": (
        "The Owner can lock months.",
        "مالک مہینے لاک کر سکتا ہے۔",
        "Months stay open. Edits are still audited.",
    ),
    "minimum_wage_check": (
        "Warns on low contract earnings.",
        "ٹھیکے کی کم کمائی پر تنبیہ۔",
        "No warning.",
    ),
    "multi_unit_packed": (
        "Packed goods in pieces, packs, cartons and bales.",
        "پیک شدہ مال پیس، پیک، کارٹن اور گانٹھ میں۔",
        "Packed goods are counted in pieces only.",
    ),
    "legacy_gatepasses": (
        "Old gatepasses for inward goods, sizing and hand-made passes.",
        "آنے والے مال، سائزنگ اور ہاتھ سے بنائے گئے پرانے گیٹ پاس۔",
        "No new gatepass of these kinds. Saved ones stay readable and can be cancelled.",
    ),
    "legacy_waste_sale": (
        "The old Waste Sale entry.",
        "ویسٹ فروخت کا پرانا اندراج۔",
        "No new Waste Sale. Saved ones stay readable and can be cancelled.",
    ),
    "legacy_production_pay": (
        "Weaver pay taken from Daily Production.",
        "بُننے والے کی اجرت روزانہ پیداوار سے۔",
        "Contract earnings come from Doffing. Saved records stay readable.",
    ),
    "legacy_b_grade": (
        "Pay deduction for B-grade cloth.",
        "بی گریڈ کپڑے پر اجرت سے کٹوتی۔",
        "No B-grade deduction. Saved records stay readable.",
    ),
    "legacy_bana_posting": (
        "Post bana wastage at production entry or at doffing.",
        "بانا ویسٹ پیداوار کے اندراج یا ڈافنگ پر درج کرنا۔",
        "Bana wastage is judged per beam at Beam Finished. Saved records stay readable.",
    ),
    "legacy_client_beams": (
        "The old Client beams tab on Sizing Output.",
        "سائزنگ آؤٹ پٹ پر گاہک کے بیم کا پرانا خانہ۔",
        "Client beams are entered on Direct Beam Receipt. Saved ones stay readable and can be cancelled.",
    ),
}
SWITCHES = {
    key: replace(switch, description=d, description_ur=u, off_behaviour=o)
    for key, switch in SWITCHES.items()
    for d, u, o in [_TEXT[key]]
}

# The guard (PF-02). One line here guards a document type or a screen; a guarded document type also needs the same
# line in private.doc_feature on the server (a new migration; a test keeps the two identical).
DOC_SWITCHES: dict[str, str] = {
    "production": "daily_production",
    "job_order": "job_work",
    "job_work_delivery": "job_work",
    "client_yarn_return": "job_work",
    "process_issue": "processing",
    "process_receipt": "processing",
    "inhouse_packing": "in_house_packing",
    "unpack": "processing",
    "client_beams": "job_work",
    "direct_beam": "direct_beam_receipt",
    "waste_sale": "legacy_waste_sale",
    "dispatch_gatepass": "dispatch_gatepass",
    "gate_left": "dispatch_gatepass",
    "earning_adjustment": "contract_pay",
    "attendance": "attendance_register",
    "contract_sheet": "contract_pay",
    "cheque_status": "cheques",
    "month_lock": "month_lock",
}
"""Document type -> switch. Off: no new entry or edit; saved entries still open, count and cancel."""

ALSO_NEEDS: dict[str, str] = {"client_beams": "direct_beam_receipt"}
"""A second switch of a type. Direct Beam Receipt off: beams come only from Sizing Output (Part 4 §4.3)."""

MENU_SWITCHES: dict[str, str] = {  # menu key -> switch: the screen is not built while the switch is off
    "operations.direct_beam_receipt": "direct_beam_receipt",
    "operations.daily_production": "daily_production",
    "operations.job_work_orders": "job_work",
    "sales.job_work_delivery": "job_work",
    "processing.process_issue": "processing",
    "processing.process_receipt": "processing",
    "processing.inhouse_packing": "in_house_packing",
    "processing.unpack": "processing",
    "processing.processor_stock": "processing",
    "sales.dispatch_gatepass": "dispatch_gatepass",
    "finance.cheque_register": "cheques",
    "finance.payment_invoices": "payment_authorization",
    "finance.payment_approval": "payment_authorization",
    "payroll.rate_card": "contract_pay",
    "payroll.earnings": "contract_pay",
    "payroll.contract_sheet": "contract_pay",
    "payroll.attendance": "attendance_register",
    "reports.processing": "processing",
}
