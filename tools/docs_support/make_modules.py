"""Appends the submodule overviews and defect registers to the module chapters. Safe to run twice."""

import pathlib
import sys

import defects

CH = pathlib.Path(sys.argv[1])
MARK = "<!-- module-extension -->"


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def extend(name, body):
    path = CH / name
    old = path.read_text(encoding="utf-8").split(MARK)[0].rstrip()
    path.write_text(f"{old}\n\n{MARK}\n\n{body.strip()}\n", encoding="utf-8", newline="\n")


# (submodule, purpose en, purpose hi, gets from en, gives to en)
OPS = [
    ("Bora Entry", "Receive yarn bags into stock", "Yarn ke bags stock mein lena", "Parties, Job Work Orders", "Yarn Stock, payables"),
    ("Yarn Purchase Return", "Send yarn back to the supplier", "Yarn supplier ko wapas", "Bora Entry", "Yarn Stock, ledger"),
    ("Sizing Input", "Send warp yarn to sizing", "Warp yarn sizing par bhejna", "Yarn Stock", "Sizing Output"),
    ("Sizing Output", "Receive beams, wastage and bill", "Beams, wastage aur bill lena", "Sizing Input", "Beam Stock, Waste, payables"),
    ("Direct Beam Receipt", "Bought or client beams", "Khareede ya client ke beams", "Parties, Quality", "Beam Stock, payables"),
    ("Beam Loading", "Load, move, feed and finish beams", "Beam load, move, weft aur finish", "Beam Stock", "Production, Doffing"),
    ("Daily Production", "Meters, weft and stops per shift", "Shift ke meters, weft aur rukawat", "Beam Loading", "Efficiency, wages"),
    ("Doffing", "Cut cloth off as thans", "Kapra than bana kar utarna", "Beam Loading", "Cloth Stock, wages"),
    ("Loom Status Board", "Running, stopped, repair", "Running, stopped, repair", "Looms", "Downtime, load checks"),
    ("Job Work Orders", "Client weaving orders", "Client ke bunai orders", "Parties, Quality", "Bora, Sizing, delivery"),
]
PROC = [
    ("Send for Processing", "Cloth to printer or packer", "Kapra printer ya packer ko", "Cloth Stock", "Receive, Stock at Processors"),
    ("Receive from Processing", "Lots back, loss, bill, claim", "Lots wapas, loss, bill, claim", "Send for Processing", "Cloth Stock, payables"),
    ("In-house Packing", "Pack into pieces in the factory", "Factory mein pieces pack", "Cloth Stock", "Packed lots, wages"),
    ("Unpack / Re-process", "Open packed goods", "Packed maal kholna", "Packed lots", "Cloth Stock"),
    ("Stock at Processors", "What each processor holds", "Har processor ke paas kya hai", "Send and Receive", "Statement"),
]
ROLES = {
    "en": ("#### Who can do what (built-in roles)\n",
           table(["Owner", "Manager", "Accountant", "Viewer"], [["Add, view, edit, cancel", "Add, view", "View", "View"]]),
           "\nApplies to every submenu of this module (`domain/permissions.py`) [S]. The Owner may change these. "
           "Only the Owner screens were run [R]."),
    "hi": ("#### Kaun kya kar sakta hai (built-in roles)\n",
           table(["Owner", "Manager", "Accountant", "Viewer"], [["Add, view, edit, cancel", "Add, view", "View", "View"]]),
           "\nIs module ke har submenu par lagta hai (`domain/permissions.py`) [S]. Owner inhein badal sakta hai. "
           "Sirf Owner ki screens chalayi gayin [R]."),
}


def overview(rows, lang):
    head = (["Submodule", "Purpose", "Gets from", "Gives to"] if lang == "en"
            else ["Submodule", "Kis kaam ka", "Kahan se leta hai", "Kahan deta hai"])
    title = "#### Submodules of this module\n" if lang == "en" else "#### Is module ke submodules\n"
    body = [[n, en if lang == "en" else hi, a, b] for n, en, hi, a, b in rows]
    r = ROLES[lang]
    return title + table(head, body) + "\n\n" + r[0] + r[1] + "\n" + r[2]



FIELDS = {
    "en": ["Defect ID", "Module / submodule", "Description", "Steps to reproduce", "Expected behaviour",
           "Actual behaviour", "Business impact", "Data integrity impact", "Potentially affected modules",
           "Known workaround", "Technical investigation", "Verification status", "Business decision required"],
    "hi": ["Defect ID", "Module / submodule", "Description", "Dobara paida karne ke steps", "Expected behaviour",
           "Actual behaviour", "Business par asar", "Data integrity par asar", "Jin modules par asar ho sakta hai",
           "Known workaround", "Technical investigation", "Verification status", "Business faisla chahiye"],
}
NONE_EN = "Unresolved. No verified workaround."
NONE_HI = "Unresolved. Koi verify shuda workaround nahi."

DEFECTS = [
    ("F1 (PD-99): editing an old Stock Adjustment changes stock",
     ["F1 / PD-99", "Inventory / Stock Adjustment",
      "Saving an edit of an old adjustment recalculates the difference against today's stock.",
      "1. Save an adjustment (system 275, counted 273). 2. Add 5 lbs to the lot by waste reuse. 3. Open the adjustment, change only the reason text, Save.",
      "Only the wording changes; the difference stays -2.",
      "System becomes 280, difference -7, balance 273. The later 5 lbs are removed (they were removed again after the test).",
      "A harmless text correction can silently change stock.",
      "High: stock quantity changes without a new count.",
      "All stock views, Sizing, Production, sales availability, Stock at Processors",
      "Do not edit old adjustments. Create a new adjustment instead, until the issue is investigated and resolved.",
      "`StockAdjustment.build` (`services/ops/inventory.py`) reads the current balance on every save, also on edit, and computes counted - system. The reopened form also shows current figures.",
      "Reproduced at runtime [R]",
      "Yes: should an edit keep the original system quantity, recalculate, or be blocked?"],
     ["F1 / PD-99", "Inventory / Stock Adjustment",
      "Purani adjustment ka edit save karne par difference aaj ke stock se dobara nikalta hai.",
      "1. Adjustment save karein (system 275, counted 273). 2. Waste reuse se lot mein 5 lbs daalein. 3. Adjustment kholein, sirf reason ka text badlein, Save.",
      "Sirf alfaaz badlein; difference -2 hi rahe.",
      "System 280 ho jata hai, difference -7, balance 273. Baad wale 5 lbs nikal jate hain.",
      "Sirf text theek karna khamoshi se stock badal sakta hai.",
      "Zyada: naye count ke baghair stock quantity badalti hai.",
      "Saare stock views, Sizing, Production, sales availability, Stock at Processors",
      "Purani adjustment edit na karein. Jab tak masla investigate aur hal na ho, nayi adjustment banayein.",
      "`StockAdjustment.build` (`services/ops/inventory.py`) har save par, edit par bhi, maujooda balance parhta hai aur counted - system nikalta hai. Dobara khula form bhi maujooda figures dikhata hai.",
      "Runtime par reproduce hua [R]",
      "Haan: edit asal system quantity rakhe, dobara hisaab kare, ya block ho?"]),
    ("F2: waste sold through Disposal is missing from Sold lbs",
     ["F2", "Inventory / Waste (Waste Stock)",
      "Waste sold with action Sell is not counted in the Sold lbs column.",
      "1. Have 13.19 lbs sizing waste. 2. Dispose 11 lbs by write off, reuse and give away. 3. Sell 1 lb with action Sell. 4. Open Waste Stock.",
      "Received 13.19, Sold 1.00, Disposed 11.00, Balance 1.19.",
      "Received 12.19, Sold 0.00, Disposed 11.00, Balance 1.19.",
      "Waste sales and waste received are under-reported.",
      "Balance is correct; two report columns are wrong.",
      "Waste Stock, anyone reconciling waste with Other Sales", NONE_EN,
      "`waste_by_source` (`services/inventory/stock.py`) counts only source `waste_sale`; a sale made by Disposal posts source `sale`, which is in no column.",
      "Reproduced at runtime [R] and read in source [S]", "No: the column should include the sale."],
     ["F2", "Inventory / Waste (Waste Stock)",
      "Sell action se bika waste Sold lbs column mein nahi gina jata.",
      "1. 13.19 lbs sizing waste ho. 2. 11 lbs write off, reuse aur give away karein. 3. Sell action se 1 lb bechein. 4. Waste Stock kholein.",
      "Received 13.19, Sold 1.00, Disposed 11.00, Balance 1.19.",
      "Received 12.19, Sold 0.00, Disposed 11.00, Balance 1.19.",
      "Waste ki sale aur received waste kam dikhte hain.",
      "Balance sahi hai; report ke do columns ghalat.",
      "Waste Stock, jo bhi waste ko Other Sales se milata ho", NONE_HI,
      "`waste_by_source` (`services/inventory/stock.py`) sirf source `waste_sale` ginta hai; Disposal se hui sale source `sale` post karti hai, jo kisi column mein nahi.",
      "Runtime par reproduce [R] aur source mein parha [S]", "Nahi: column mein sale shamil honi chahiye."]),
    ("F3: opening yarn has no column in Yarn Stock",
     ["F3", "Inventory / Yarn Stock",
      "Yarn entered by Opening Stock is in the balance but in no movement column.",
      "1. Enter an opening yarn lot of 200 lbs. 2. Open Yarn Stock.",
      "The columns add up to the balance.",
      "Received 0.00, Balance 200.",
      "The row cannot be explained from its columns.",
      "Balance is correct; presentation is incomplete.",
      "Yarn Stock and its exports", NONE_EN + " Stock Movement History does list the opening movement [R].",
      "`yarn_stock` (`services/inventory/stock.py`) has no column for source `opening`, nor for `sale` (the sale case was not run [NV]).",
      "Opening case reproduced [R]; sale case source only [S]",
      "Yes: which column, or a new one?"],
     ["F3", "Inventory / Yarn Stock",
      "Opening Stock se aaya yarn balance mein hai magar kisi movement column mein nahi.",
      "1. 200 lbs ka opening yarn lot likhein. 2. Yarn Stock kholein.",
      "Columns ka jama balance ke barabar ho.",
      "Received 0.00, Balance 200.",
      "Row apne columns se samajh nahi aati.",
      "Balance sahi hai; dikhawa adhoora.",
      "Yarn Stock aur us ke exports", NONE_HI + " Stock Movement History mein opening movement dikhti hai [R].",
      "`yarn_stock` (`services/inventory/stock.py`) mein source `opening` ka column nahi, na `sale` ka (sale wala case nahi chalaya [NV]).",
      "Opening case reproduce [R]; sale case sirf source [S]",
      "Haan: kaunsa column, ya naya?"]),
    ("F4: processed, split and fent thans show Adjusted out",
     ["F4", "Inventory / Cloth Stock (By Item)",
      "A than that left grey stock by processing, split or fent shows status Adjusted out.",
      "1. Send a than for processing and receive it, or split it, or mark it as fent. 2. Open Cloth Stock, By Item.",
      "A status naming what happened.",
      "Status Adjusted out although no adjustment was made (TH-0001, TH-0007, TH-0008).",
      "Staff may think stock was written off by hand.",
      "Meters are correct; the status is misleading.",
      "Cloth Stock, than tracing, exports", NONE_EN + " The than's movements in Stock Movement History show the real cause [R].",
      "`than_status` (`services/inventory/stock.py`) returns At processor while a balance is there, then Sold or Delivered; anything else falls back to Adjusted out.",
      "Reproduced [R] and read in source [S]",
      "Yes: what the status names should be."],
     ["F4", "Inventory / Cloth Stock (By Item)",
      "Processing, split ya fent se grey stock chhorne wala than Adjusted out dikhta hai.",
      "1. Than processing par bhej kar wapas lein, ya split karein, ya fent mark karein. 2. Cloth Stock, By Item kholein.",
      "Status batae ke kya hua.",
      "Koi adjustment na hone ke bawajood status Adjusted out (TH-0001, TH-0007, TH-0008).",
      "Staff samajh sakta hai ke stock haath se write off hua.",
      "Meters sahi; status gumrah karta hai.",
      "Cloth Stock, than tracing, exports", NONE_HI + " Stock Movement History mein than ki movements asal wajah dikhati hain [R].",
      "`than_status` (`services/inventory/stock.py`) processor par balance ho to At processor, phir Sold ya Delivered; baqi sab Adjusted out.",
      "Reproduce [R] aur source mein parha [S]",
      "Haan: status ke naam kya hon."]),
    ("F5: Where-Is mixes sold waste into cloth",
     ["F5", "Inventory / Cloth Stock (Where-Is)",
      "Sold waste awaiting dispatch appears in the cloth table.",
      "1. Sell 1 lb of waste and do not make the gatepass. 2. Open Cloth Stock, Where-Is.",
      "Only cloth quantities.",
      "A row with an empty quality; 1.00 (lbs) is added to Sold Awaiting Dispatch.",
      "The total cannot be read as cloth.",
      "No stored data is wrong; a total mixes units.",
      "Where-Is view and exports", NONE_EN,
      "`where_is` (`services/inventory/cloth.py`) includes every movement at the sold-awaiting-dispatch place; waste movements have no quality.",
      "Reproduced [R], seen on screen [U]",
      "Yes: hide waste there, or show it separately?"],
     ["F5", "Inventory / Cloth Stock (Where-Is)",
      "Bika hua magar dispatch na hua waste kapre ke table mein aata hai.",
      "1. 1 lb waste bechein, gatepass na banayein. 2. Cloth Stock, Where-Is kholein.",
      "Sirf kapre ki quantities.",
      "Khali quality wali row; Sold Awaiting Dispatch mein 1.00 (lbs) jama.",
      "Total ko kapra samajh kar parha nahi ja sakta.",
      "Stored data ghalat nahi; total mein units mil jate hain.",
      "Where-Is view aur exports", NONE_HI,
      "`where_is` (`services/inventory/cloth.py`) sold-awaiting-dispatch ki har movement leta hai; waste movements ki quality nahi hoti.",
      "Reproduce [R], screen par dekha [U]",
      "Haan: waste wahan chhupayein ya alag dikhayein?"]),
    ("F6: opening waste of a client is booked as Own",
     ["F6", "Inventory / Opening Stock (Waste)",
      "The Waste tab accepts Owner = Client but stores the waste as Own.",
      "1. Opening Stock, Waste tab. 2. Owner Client, choose the client. 3. Save. 4. Look at the waste owner.",
      "Waste owned by the client, or the choice refused.",
      "Stored owner is own.",
      "Client property is shown as ours and could be sold.",
      "High: wrong owner on a stock movement.",
      "Waste Stock, Disposal, Stock Summary, job work reconciliation",
      NONE_EN,
      "`OpeningWaste.rows` (`services/ops/opening.py`) sets owner own and calls `p.movement` without an owner.",
      "Reproduced [R] and read in source [S]",
      "Yes: allow client opening waste, or remove the choice?"],
     ["F6", "Inventory / Opening Stock (Waste)",
      "Waste tab Owner = Client qabool karta hai magar waste Own ke naam save hota hai.",
      "1. Opening Stock, Waste tab. 2. Owner Client, client chunein. 3. Save. 4. Waste ka owner dekhein.",
      "Waste client ka ho, ya choice refuse ho.",
      "Stored owner own hai.",
      "Client ka maal hamara dikhta hai aur bik sakta hai.",
      "Zyada: stock movement par ghalat owner.",
      "Waste Stock, Disposal, Stock Summary, job work reconciliation",
      NONE_HI,
      "`OpeningWaste.rows` (`services/ops/opening.py`) owner own set karta hai aur `p.movement` bina owner ke bulata hai.",
      "Reproduce [R] aur source mein parha [S]",
      "Haan: client ka opening waste allow ho, ya choice hata di jaye?"]),
    ("F7: two Opening Stock tabs are numbered 3",
     ["F7", "Inventory / Opening Stock",
      "Grey Cloth and Printed, Packed, Fents are both numbered 3.",
      "Open Opening Stock and read the tab names.",
      "Each tab has its own number.",
      "Two tabs start with 3.",
      "Minor confusion in training.",
      "None.",
      "Opening Stock screen", NONE_EN + " Use the tab name, not the number.",
      "Tab labels in `ui/pages/operations.py` both start with 3.",
      "Seen on screen [U] and in source [S]",
      "No."],
     ["F7", "Inventory / Opening Stock",
      "Grey Cloth aur Printed, Packed, Fents dono par number 3 hai.",
      "Opening Stock khol kar tab ke naam parhein.",
      "Har tab ka apna number ho.",
      "Do tabs 3 se shuru hote hain.",
      "Training mein halki uljhan.",
      "Koi nahi.",
      "Opening Stock screen", NONE_HI + " Number nahi, tab ka naam istemal karein.",
      "`ui/pages/operations.py` mein dono tab labels 3 se shuru.",
      "Screen par [U] aur source mein [S]",
      "Nahi."]),
]
TITLES_HI = [
    "F1 (PD-99): purani Stock Adjustment edit karne se stock badalta hai",
    "F2: Disposal se bika waste Sold lbs mein nahi",
    "F3: opening yarn ka Yarn Stock mein column nahi",
    "F4: process, split aur fent hue thans Adjusted out dikhte hain",
    "F5: Where-Is mein bika waste kapre ke saath mil jata hai",
    "F6: client ka opening waste Own ke naam book hota hai",
    "F7: Opening Stock ke do tabs par number 3",
]

for i, lang in enumerate(("en", "hi")):
    title = "#### Defect register (audit of 27-12-2026)" if i == 0 else "#### Defect register (27-12-2026 ka audit)"
    intro = ("F1 to F7, P1 and P2 are open. No application code was changed." if i == 0
             else "F1 se F7, P1 aur P2 open hain. Application code mein koi tabdeeli nahi ki gayi.")
    parts = [title, "", intro, ""]
    for n, (name, en, hi) in enumerate(DEFECTS):
        values = en if i == 0 else hi
        assert len(values) == len(FIELDS[lang])
        parts += [f"##### {name if i == 0 else TITLES_HI[n]}", "",
                  table(["Item", "Detail"] if i == 0 else ["Item", "Tafseel"],
                        [list(x) for x in zip(FIELDS[lang], values)]), ""]
    for code, where in (("P1", "inventory.stock_adjustment"), ("P2", "inventory.opening_stock")):
        parts += [defects.note(code, where, i), ""]
    extend(f"module_inventory.{lang}.md", "\n".join(parts))

# module, its overview rows, the defects in it
REGISTERS = (
    ("operations", OPS, (("P2", "operations.bora_entry"), ("P2", "operations.sizing_output"),
                           ("P2", "operations.direct_beam_receipt"))),
    ("processing", PROC, (("P1", "processing.unpack"), ("P1", "processing.inhouse_packing"))),
)
for i, lang in enumerate(("en", "hi")):
    for module, rows, found in REGISTERS:
        parts = [overview(rows, lang), "", "#### Defect register (27-12-2026)", "",
                 ["Open defects. No application code was changed.",
                  "Open defects. Application code mein koi tabdeeli nahi ki gayi."][i], ""]
        for code, where in found:
            parts += [f"##### {where.split('.')[1]}", "", defects.note(code, where, i), ""]
        if module == "processing":
            parts += [defects.OUTSIDE[i], ""]
        extend(f"module_{module}.{lang}.md", "\n".join(parts))
print("ok")
