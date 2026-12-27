"""The two raw-ID display defects, in English and Hinglish, used by docs_compose.py (submodule chapters) and
make_modules.py (module defect registers). One source, so the two cannot drift. Index 0 = English, 1 = Hinglish.
Evidence: tools/docs_sweep_raw_ids.py and the reproductions of 27-12-2026.
"""

from __future__ import annotations

HEAD = (["Item", "Detail"], ["Item", "Tafseel"])
NAMES = (
    "Actual behaviour", "Expected outcome (wanted result, not a confirmed business rule)", "Steps to reproduce",
    "Affected views", "User impact", "Technical cause", "Source evidence", "Database relationship",
    "Code change required", "Verification status",
)  # fmt: skip
NAMES_HI = (
    "Actual behaviour", "Expected nateeja (matlooba nateeja, confirm shuda business rule nahi)",
    "Dobara paida karne ke steps", "Jin views par asar", "User par asar", "Technical wajah", "Source ka saboot",
    "Database relationship", "Code change chahiye", "Verification status",
)  # fmt: skip

TITLE = {
    "P1": ("P1: internal ID shown instead of a processed lot number",
           "P1: processed lot number ke bajaye internal ID dikhta hai"),
    "P2": ("P2: a cancelled entry's Effects tab shows internal IDs",
           "P2: cancelled entry ke Effects tab mein internal IDs dikhte hain"),
}  # fmt: skip

_P1_CAUSE = (
    "`services/detail_service.py`: the name list `_NAMED` has no `processed_lot`, so `_name` returns the ID unchanged. "
    "In the line tabs a nested value is also printed with its stored key (`packed_lot_id`, `printed_lot_id`).",
    "`services/detail_service.py`: naam wali list `_NAMED` mein `processed_lot` nahi, is liye `_name` ID ko waise hi "
    "lautata hai. Line tabs mein nested value apni stored key (`packed_lot_id`, `printed_lot_id`) ke saath chhapti hai.",  # noqa: E501
)
_P1_SOURCE = (
    "`_NAMED`, `_name`, `_text`, `_document` in `services/detail_service.py`; view `processed_lot` in "
    "`migrations/0055_opening_stock.sql`.",
    "`services/detail_service.py` mein `_NAMED`, `_name`, `_text`, `_document`; `migrations/0055_opening_stock.sql` "
    "mein view `processed_lot`.",
)
_P1_RELATION = (
    "The stored ID (`lot_id`, `processed_lot_id`, or `packed_lot_id` / `printed_lot_id` inside `sources`) points to "
    "`processed_lot.id`; the number is `processed_lot.lot_no`.",
    "Stored ID (`lot_id`, `processed_lot_id`, ya `sources` ke andar `packed_lot_id` / `printed_lot_id`) "
    "`processed_lot.id` ki taraf ishara karta hai; number `processed_lot.lot_no` hai.",
)
_P1_CHANGE = (
    "Yes, in the display only. As a test, `processed_lot` was added to the list in memory: the Unpack, In-house "
    "Packing and Stock Adjustment findings disappeared. Hidden-field rules with that change were not tested. No file "
    "was changed. The line-tab key names would remain.",
    "Haan, sirf display mein. Test ke taur par `processed_lot` memory mein list mein add kiya: Unpack, In-house "
    "Packing aur Stock Adjustment wale masle ghayab ho gaye. Is tabdeeli ke saath hidden-field rules test nahi hue. "
    "Koi file nahi badli. Line tab ke key naam phir bhi rahenge.",
)
_P1_STATUS = (
    "[R] built the Detail View on throwaway databases, working tree; Unpack also on the last commit. [S]",
    "[R] throwaway databases par Detail View banaya, working tree; Unpack last commit par bhi. [S]",
)

# defect code -> where it is -> the ten values, in the order of NAMES
ENTRIES = {
    ("P1", "processing.unpack"): (
        ("Summary row *Packed Lot* shows an ID such as `b249d548-ce64-49ff-9cee-a65906ff8f24`; the Lines tab column "
         "*Sources* shows `packed_lot_id: <ID>`.",
         "Summary row *Packed Lot* mein `b249d548-ce64-49ff-9cee-a65906ff8f24` jaisa ID; Lines tab ke *Sources* column "
         "mein `packed_lot_id: <ID>`."),
        ("The packed lot number, for example PK-0001, in both places.",
         "Dono jagah packed lot number, misaal PK-0001."),
        ("1. Unpack / Re-process: open a packed lot and save. 2. Click the entry in the list. 3. Read Summary and Lines.",  # noqa: E501
         "1. Unpack / Re-process: koi packed lot kholein aur save karein. 2. List mein entry par click karein. "
         "3. Summary aur Lines parhein."),
        ("Unpack Detail View: Summary and Lines.", "Unpack Detail View: Summary aur Lines."),
        ("The user cannot read which lot was opened from those places. The Summary also has a *Lot no* row with the "
         "number. Print / PDF: not checked.",
         "User un jaghon se nahi parh sakta ke kaunsa lot khola gaya. Summary mein *Lot no* row mein number bhi hai. "
         "Print / PDF: check nahi hua."),
        _P1_CAUSE, _P1_SOURCE, _P1_RELATION, _P1_CHANGE, _P1_STATUS,
    ),
    ("P1", "processing.inhouse_packing"): (
        ("Lines tab column *Sources* shows `printed_lot_id: <ID> · meters: 200`.",
         "Lines tab ke *Sources* column mein `printed_lot_id: <ID> · meters: 200`."),
        ("The printed lot number, for example PL-0001, with a readable label.",
         "Printed lot number, misaal PL-0001, parhne layak label ke saath."),
        ("1. In-house Packing: pack a printed lot and save. 2. Click the entry. 3. Open the Lines tab.",
         "1. In-house Packing: printed lot pack karke save karein. 2. Entry par click karein. 3. Lines tab kholein."),
        ("In-house Packing Detail View: Lines.", "In-house Packing Detail View: Lines."),
        ("The source lot of a packed lot cannot be read from that column. Print / PDF: not checked.",
         "Us column se packed lot ka source lot nahi parha ja sakta. Print / PDF: check nahi hua."),
        _P1_CAUSE, _P1_SOURCE, _P1_RELATION, _P1_CHANGE, _P1_STATUS,
    ),
    ("P1", "inventory.stock_adjustment"): (
        ("Summary row *Printed / Packed / Fent Lot* shows an internal ID.",
         "Summary row *Printed / Packed / Fent Lot* mein internal ID."),
        ("The lot number, for example PL-0001.", "Lot number, misaal PL-0001."),
        ("1. Stock Adjustment: Stock Place Printed, choose a lot, enter a counted quantity and reason, save. 2. Click "
         "the entry.",
         "1. Stock Adjustment: Stock Place Printed, lot chunein, ginti aur reason likhein, save karein. 2. Entry par "
         "click karein."),
        ("Stock Adjustment Detail View of a printed, packed or fent lot: Summary.",
         "Printed, packed ya fent lot ki Stock Adjustment Detail View: Summary."),
        ("The user cannot read which lot was adjusted. No readable lot number row was found. Print / PDF: not checked.",
         "User nahi parh sakta ke kaunsa lot adjust hua. Parhne layak lot number wali row nahi mili. Print / PDF: "
         "check nahi hua."),
        _P1_CAUSE, _P1_SOURCE, _P1_RELATION, _P1_CHANGE, _P1_STATUS,
    ),
}  # fmt: skip


def _cancelled(steps: tuple[str, str], where: tuple[str, str]) -> tuple:
    return (
        ("After the entry is cancelled, the Effects tab, table *Stock movements*, column *Item* shows an internal ID.",
         "Entry cancel karne ke baad Effects tab, table *Stock movements*, column *Item* mein internal ID."),
        ("The lot or beam number, as before the cancel.", "Lot ya beam number, jaisa cancel se pehle."),
        steps, where,
        ("The history of a cancelled entry cannot be read by lot or beam number. Stock figures are not affected.",
         "Cancelled entry ki history lot ya beam number se nahi parhi ja sakti. Stock figures par asar nahi."),
        ("The number is looked up in a view that no longer returns the lots or beams of a cancelled entry, so `_name` "
         "returns the ID.",
         "Number aisi view se dhoonda jata hai jo cancelled entry ke lots ya beams nahi lautati, is liye `_name` ID "
         "lautata hai."),
        ("`_name` and `_NAMED` in `services/detail_service.py`; views `yarn_lot` and `beam`.",
         "`services/detail_service.py` mein `_name` aur `_NAMED`; views `yarn_lot` aur `beam`."),
        ("`stock_movement.lot_id` / `beam_id` point to rows that `yarn_lot` / `beam` do not return after the cancel.",
         "`stock_movement.lot_id` / `beam_id` aisi rows ki taraf hain jo cancel ke baad `yarn_lot` / `beam` nahi "
         "lautatein."),
        ("Yes, in the display. No fix was tried.", "Haan, display mein. Koi fix try nahi ki."),
        ("[R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn and Opening Beams on throwaway databases, "
         "working tree. A cancelled Sizing Input, Unpack, In-house Packing and Receive from Processing showed no ID. "
         "Other entry types: not tested. [S]",
         "[R] Bora Entry, Sizing Output, Direct Beam Receipt, Opening Yarn aur Opening Beams throwaway databases par, "
         "working tree. Cancelled Sizing Input, Unpack, In-house Packing aur Receive from Processing mein ID nahi "
         "dikha. Doosri entry types: test nahi hui. [S]"),
    )  # fmt: skip


ENTRIES["P2", "operations.bora_entry"] = _cancelled(
    ("1. Bora Entry: save a lot. 2. Cancel the entry with a reason. 3. Open it again, Effects tab.",
     "1. Bora Entry: aik lot save karein. 2. Reason ke saath entry cancel karein. 3. Dobara kholein, Effects tab."),
    ("Cancelled Bora Entry Detail View: Effects.", "Cancelled Bora Entry Detail View: Effects."),
)  # fmt: skip
ENTRIES["P2", "inventory.opening_stock"] = _cancelled(
    ("1. Opening Stock: save opening yarn or beams. 2. Cancel the entry. 3. Open it again, Effects tab.",
     "1. Opening Stock: opening yarn ya beams save karein. 2. Entry cancel karein. 3. Dobara kholein, Effects tab."),
    ("Cancelled Opening Yarn and Opening Beams Detail Views: Effects.",
     "Cancelled Opening Yarn aur Opening Beams Detail Views: Effects."),
)  # fmt: skip

PICTURES = {("P1", "processing.unpack"): "unpack_detail.png",
            ("P2", "operations.bora_entry"): "bora_entry_cancelled_effects.png"}  # fmt: skip

ENTRIES["P2", "operations.sizing_output"] = _cancelled(
    ("1. Sizing Output: receive beams and save. 2. Cancel the entry before a beam is used. 3. Effects tab.",
     "1. Sizing Output: beams receive karke save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab."),
    ("Cancelled Sizing Output Detail View: Effects.", "Cancelled Sizing Output Detail View: Effects."),
)  # fmt: skip
ENTRIES["P2", "operations.direct_beam_receipt"] = _cancelled(
    ("1. Direct Beam Receipt: save a beam. 2. Cancel the entry before the beam is used. 3. Effects tab.",
     "1. Direct Beam Receipt: aik beam save karein. 2. Beam use hone se pehle cancel karein. 3. Effects tab."),
    ("Cancelled Direct Beam Receipt Detail View: Effects.", "Cancelled Direct Beam Receipt Detail View: Effects."),
)  # fmt: skip

# seen by the sweep in modules that have no chapters yet: recorded in the Processing register only
OUTSIDE = (
    "**Also observed outside the documented modules [R]:** Sales Invoice, Lines, *Item* shows `grey|<ID>`; Dispatch "
    "Gatepass, Lines, *Item Waiting* shows `<ID>|packed_lot_id|<ID>`. Cause not investigated. Sales is not documented "
    "yet.",
    "**Documented modules ke bahar bhi dekha [R]:** Sales Invoice, Lines, *Item* mein `grey|<ID>`; Dispatch Gatepass, "
    "Lines, *Item Waiting* mein `<ID>|packed_lot_id|<ID>`. Wajah check nahi hui. Sales abhi document nahi hua.",
)


def note(code: str, where: str, lang: int) -> str:
    """The defect as a heading and a two-column table."""
    names = (NAMES, NAMES_HI)[lang]
    values = [v[lang].replace("|", "\\|") for v in ENTRIES[code, where]]
    rows = "\n".join(f"| {n} | {v} |" for n, v in zip(names, values, strict=True))
    head = " | ".join(HEAD[lang])
    picture = PICTURES.get((code, where))
    shown = f"\n\n![{code}](screenshots/{picture})" if picture else ""
    return f"**Defect {TITLE[code][lang]}**\n\n| {head} |\n|---|---|\n{rows}{shown}"
