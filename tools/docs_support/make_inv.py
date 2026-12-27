"""Writes the Inventory .add files (sections 7, 8 for views, 12, 15) in both languages."""

import pathlib
import sys

OUT = pathlib.Path(sys.argv[1])


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


# key: {section: (english_head, english_rows, hinglish_head, hinglish_rows)}
CALC_H = (["Value or check", "Rule"], ["Value ya check", "Rule"])
EDGE_H = (["Edge case", "What happens", "Evidence"], ["Edge case", "Kya hota hai", "Evidence"])
CHG_H = (["If you change", "Also check"], ["Agar aap badlein", "Yeh bhi check karein"])
FLOW_H = (["Step", "What happens"], ["Qadam", "Kya hota hai"])

# every row is (english cells, hinglish cells)
DATA = {
    "stock_summary": {
        7: [
            (["Tile quantity", "Sum of live movements at the place, after Owner and Up to filters"],
             ["Tile ki quantity", "Us jagah ki live movements ka jama, Owner aur Up to filter ke baad"]),
            (["Stock Value (Own)", "Own yarn at lot rate + own cloth with known cost"],
             ["Stock Value (Own)", "Apna yarn lot rate par + apna kapra jis ki cost maloom ho"]),
            (["Negative tile", "Shown red"], ["Minus wali tile", "Laal dikhti hai"]),
        ],
        8: [
            (["1. Open or filter", "`SummaryPage` calls `stock.summary()`"],
             ["1. Kholna ya filter", "`SummaryPage` `stock.summary()` bulata hai"]),
            (["2. Read", "Local SQLite view `stock_movement_live` only"],
             ["2. Parhna", "Sirf local SQLite view `stock_movement_live`"]),
            (["3. Show", "Tiles are drawn; nothing is written or uploaded"],
             ["3. Dikhana", "Tiles banti hain; kuch likha ya upload nahi hota"]),
        ],
        12: [
            (["No stock at a place", "Zero or no tile", "[S]"], ["Jagah par stock nahi", "Zero ya tile nahi", "[S]"]),
            (["Some cost unknown", "Value tile says yarn only", "[S]"],
             ["Kuch cost na maloom", "Value tile yarn only kehti hai", "[S]"]),
            (["Date in the past", "Only movements up to that date", "[S]"],
             ["Purani date", "Sirf us date tak ki movements", "[S]"]),
        ],
        15: [
            (["A new stock place", "Tiles, Movement History `PLACES`, adjustment places"],
             ["Nayi stock jagah", "Tiles, Movement History `PLACES`, adjustment places"]),
            (["Cost rules", "Value tile and who may see it"], ["Cost ke rules", "Value tile aur kaun dekh sakta hai"]),
        ],
    },
    "yarn_stock": {
        7: [
            (["Balance lbs", "Sum of the lot's movements in Tana and Bana stores"],
             ["Balance lbs", "Lot ki Tana aur Bana store movements ka jama"]),
            (["Value", "Balance × rate per lb (cost rights only)"],
             ["Value", "Balance × rate per lb (sirf cost ka haq ho)"]),
            (["Days in Stock", "Today − lot date"], ["Days in Stock", "Aaj − lot ki date"]),
        ],
        8: [
            (["1. Filter", "Owner, Lot, Count, Up to"], ["1. Filter", "Owner, Lot, Count, Up to"]),
            (["2. Read", "`stock.yarn_stock()` groups movements by lot and source"],
             ["2. Parhna", "`stock.yarn_stock()` movements ko lot aur source ke hisaab se jorta hai"]),
            (["3. Show", "One row per lot; no write"], ["3. Dikhana", "Har lot ki ek row; kuch likha nahi jata"]),
        ],
        12: [
            (["Opening lot", "Balance without a matching column (F3)", "[R]"],
             ["Opening lot", "Column ke baghair balance (F3)", "[R]"]),
            (["Waste reused into the lot", "Counted under Received", "[R]"],
             ["Lot mein reuse hua waste", "Received mein gina jata hai", "[R]"]),
            (["Negative balance", "Row shaded red", "[S]"], ["Minus balance", "Row laal", "[S]"]),
        ],
        15: [
            (["A new kind of yarn movement", "Add its column, or columns stop adding to the balance"],
             ["Yarn ki nayi movement", "Us ka column add karein, warna columns balance ke barabar nahi honge"]),
            (["Lot costing", "Value column, Stock Summary value tile"],
             ["Lot costing", "Value column, Stock Summary value tile"]),
        ],
    },
    "beam_stock": {
        7: [
            (["Meters of Tana Left", "Full length for Ready; sum of On loom movements when loaded"],
             ["Meters of Tana Left", "Ready ki poori length; load ho to On loom movements ka jama"]),
            (["Expected Cloth Left", "Meters left ÷ (1 + tana crimp)"],
             ["Expected Cloth Left", "Bache meters ÷ (1 + tana crimp)"]),
        ],
        8: [
            (["1. Filter", "Owner, Lot, Quality, Count"], ["1. Filter", "Owner, Lot, Quality, Count"]),
            (["2. Read", "`stock.beam_stock()` reads `beam`, `beam_load` and movements"],
             ["2. Parhna", "`stock.beam_stock()` `beam`, `beam_load` aur movements parhta hai"]),
            (["3. Show", "One row per beam; no write"], ["3. Dikhana", "Har beam ki ek row; kuch likha nahi jata"]),
        ],
        12: [
            (["Finished beam", "Stays in the list with 0 m", "[R]"], ["Finished beam", "0 m ke saath list mein", "[R]"]),
            (["Opening beam", "Source shows Direct Receipt", "[R]"],
             ["Opening beam", "Source Direct Receipt dikhta hai", "[R]"]),
            (["Beam without quality", "Crimp taken from Settings", "[S]"],
             ["Quality ke baghair beam", "Crimp Settings se", "[S]"]),
        ],
        15: [
            (["Tana crimp in a quality", "Expected Cloth Left of existing beams changes"],
             ["Quality ka tana crimp", "Purane beams ka Expected Cloth Left badal jata hai"]),
            (["Beam statuses", "Loading, board and this filter"], ["Beam statuses", "Loading, board aur yeh filter"]),
        ],
    },
    "grey_cloth_stock": {
        7: [
            (["By Quality meters", "Sum of Grey cloth movements per quality, grade, owner"],
             ["By Quality meters", "Quality, grade, owner ke hisaab se Grey cloth movements ka jama"]),
            (["Than count", "Only thans with meters left"], ["Than ki ginti", "Sirf meters wale thans"]),
            (["Where-Is columns", "Balance of each processing stage per quality and owner"],
             ["Where-Is columns", "Har quality aur owner ke har processing stage ka balance"]),
        ],
        8: [
            (["1. Choose tab and filter", "Owner, Quality, Up to"], ["1. Tab aur filter", "Owner, Quality, Up to"]),
            (["2. Read", "`stock.py` and `cloth.py` read thans, lots and movements"],
             ["2. Parhna", "`stock.py` aur `cloth.py` thans, lots aur movements parhte hain"]),
            (["3. Show", "Tables; double click opens history; no write"],
             ["3. Dikhana", "Tables; double click se history; kuch likha nahi jata"]),
        ],
        12: [
            (["Processed, split or fent than", "Shows Adjusted out (F4)", "[R]"],
             ["Process, split ya fent hua than", "Adjusted out dikhta hai (F4)", "[R]"]),
            (["Sold waste", "Row with blank quality in Where-Is (F5)", "[R]"],
             ["Bika hua waste", "Where-Is mein bina quality ki row (F5)", "[R]"]),
            (["Processing off", "Only grey views", "[S]"], ["Processing off", "Sirf grey views", "[S]"]),
        ],
        15: [
            (["A new movement that takes cloth", "`than_status`, or the than shows Adjusted out"],
             ["Kapra lene wali nayi movement", "`than_status`, warna than Adjusted out dikhega"]),
            (["Grades", "By Quality grouping, sales pickers"], ["Grades", "By Quality grouping, sales pickers"]),
        ],
    },
    "movement_history": {
        7: [
            (["Order", "Newest date and time first"], ["Tarteeb", "Sab se nayi date aur time pehle"]),
            (["+ / − Quantity", "The signed movement as posted"], ["+ / − Quantity", "Post hui movement apne nishan ke saath"]),
            (["Reversal", "An edit or cancel adds an opposite row"], ["Reversal", "Edit ya cancel ulti row add karta hai"]),
        ],
        8: [
            (["1. Filter", "Owner, Lot, Quality, Count, From, Up to"],
             ["1. Filter", "Owner, Lot, Quality, Count, From, Up to"]),
            (["2. Read", "`stock.movements()` reads `stock_movement_live`, 500 rows at a time"],
             ["2. Parhna", "`stock.movements()` `stock_movement_live` se ek dafa 500 rows"]),
            (["3. Open source", "A row click opens the entry that posted it"],
             ["3. Source kholna", "Row click us entry ko kholta hai jis ne post kiya"]),
        ],
        12: [
            (["Fent entry", "Listed as Regrade", "[R]"], ["Fent entry", "Regrade ke naam se", "[R]"]),
            (["Waste sale", "Listed as Sale", "[R]"], ["Waste sale", "Sale ke naam se", "[R]"]),
            (["User not synced", "Identifier shown instead of name", "[R]"],
             ["User sync na hua", "Naam ki jagah identifier", "[R]"]),
        ],
        15: [
            (["A new entry that posts stock", "`SOURCES` list, or its code is shown"],
             ["Stock post karne wali nayi entry", "`SOURCES` list, warna code dikhega"]),
            (["Movement columns", "Every stock view and export"], ["Movement ke columns", "Har stock view aur export"]),
        ],
    },
    "waste": {
        7: [
            (["Balance per source and owner", "Sum of waste movements"],
             ["Har source aur owner ka balance", "Waste movements ka jama"]),
            (["Order of consumption", "Oldest waste of the type first"],
             ["Kis tarteeb se nikalta hai", "Us type ka sab se purana waste pehle"]),
            (["Sale amount", "lbs × rate per lb"], ["Sale amount", "lbs × rate per lb"]),
            (["Quantity check", "`lbs: only <n> lbs of this waste are in stock`"],
             ["Quantity check", "`lbs: only <n> lbs of this waste are in stock`"]),
        ],
        12: [
            (["Client's waste", "Only return or write off", "[S]"], ["Client ka waste", "Sirf wapsi ya write off", "[S]"]),
            (["Sold through Sell", "Not counted in Sold lbs (F2)", "[R]"],
             ["Sell se bika", "Sold lbs mein nahi gina (F2)", "[R]"]),
            (["Waste tracking off", "New waste written off by its own entry", "[S]"],
             ["Waste tracking off", "Naya waste apni entry hi write off karti hai", "[S]"]),
        ],
        15: [
            (["A new waste source", "Six rows of Waste Stock, form list, adjustment list (three types today)"],
             ["Naya waste source", "Waste Stock ki chhe rows, form list, adjustment list (abhi teen types)"]),
            (["Sell path", "Other Sales, bills, gatepass, Sold lbs column"],
             ["Sell ka raasta", "Other Sales, bills, gatepass, Sold lbs column"]),
        ],
    },
    "than_tools": {
        7: [
            (["Split sum", "Pieces + cut loss = meters in stock"], ["Split ka jama", "Pieces + cut loss = stock ke meters"]),
            (["Piece cost", "Than cost per meter × piece meters"], ["Piece ki cost", "Than cost per meter × piece meters"]),
            (["Regrade pay", "New grade pay − old grade pay, at doffing date rates"],
             ["Regrade pay", "Naye grade ki pay − purane ki, doffing date ke rates par"]),
            (["Checks", "`choose a than`; `is before <no> was made`; `is not in stock`; `is the grade it already has`; `a split makes two or more pieces`"],
             ["Checks", "`choose a than`; `is before <no> was made`; `is not in stock`; `is the grade it already has`; `a split makes two or more pieces`"]),
        ],
        12: [
            (["Than partly sent out", "Only meters still in stock are acted on", "[S]"],
             ["Than ka hissa bahar", "Sirf stock mein bache meters par amal", "[S]"]),
            (["Regrade of a split piece", "No earnings change: it has no shares", "[S]"],
             ["Split piece ka regrade", "Earnings nahi badaltin: us ke shares nahi", "[S]"]),
            (["Piece used later", "Split cannot be cancelled", "[R]"],
             ["Piece baad mein istemal", "Split cancel nahi hota", "[R]"]),
        ],
        15: [
            (["Piece numbering", "Labels, sales pickers, history"], ["Piece numbering", "Labels, sales pickers, history"]),
            (["Grade pay rules", "Contract Rate Card, Worker Ledger"], ["Grade pay rules", "Contract Rate Card, Worker Ledger"]),
        ],
    },
    "yarn_use_change": {
        7: [
            (["Limit", "Not above the lot's balance in the from store"],
             ["Had", "From store mein lot ke balance se zyada nahi"]),
            (["From store", "Always the other one than Move to"], ["From store", "Hamesha Move to ke ilawa wali"]),
            (["Checks", "`change_reason: required`; `lbs: only <n> lbs of this lot are in the <use> store`"],
             ["Checks", "`change_reason: required`; `lbs: only <n> lbs of this lot are in the <use> store`"]),
        ],
        12: [
            (["Client lot", "Stays the client's", "[S]"], ["Client ka lot", "Client ka hi rehta hai", "[S]"]),
            (["Moved yarn already used", "Cancel expected to be refused", "[NV]"],
             ["Move hua yarn istemal ho chuka", "Cancel refuse hona chahiye", "[NV]"]),
        ],
        15: [
            (["Lot use rules (`used_as`)", "Sizing lot list, bana lot list, waste reuse, adjustment"],
             ["Lot istemal ke rules (`used_as`)", "Sizing aur bana lot ki lists, waste reuse, adjustment"]),
        ],
    },
    "stock_adjustment": {
        7: [
            (["Difference", "Counted − system quantity"], ["Difference", "Counted − system quantity"]),
            (["System quantity", "Balance of that item, place and owner, calculated at save time"],
             ["System quantity", "Us item, jagah aur owner ka balance, save ke waqt"]),
            (["Waste shortage", "Taken from the oldest waste first"], ["Waste ki kami", "Sab se purane waste se pehle"]),
            (["Checks", "`adjust_reason: required`; `is the same as the system quantity`; `is not a lot of this store`; `was not sent on that issue`"],
             ["Checks", "`adjust_reason: required`; `is the same as the system quantity`; `is not a lot of this store`; `was not sent on that issue`"]),
        ],
        12: [
            (["Editing an old entry", "Difference is recalculated against today (F1, PD-99)", "[R]"],
             ["Purani entry edit karna", "Difference aaj ke stock se dobara (F1, PD-99)", "[R]"]),
            (["Not the Owner", "Refused", "[R]"], ["Owner nahi", "Refuse", "[R]"]),
            (["Counted equals system", "Refused", "[R]"], ["Counted aur system barabar", "Refuse", "[R]"]),
        ],
        15: [
            (["A new stock place", "Place list, system-quantity filters, server function"],
             ["Nayi stock jagah", "Place list, system quantity filters, server function"]),
            (["Edit behaviour", "Needs a business decision first (PD-99)"],
             ["Edit ka behaviour", "Pehle business faisla chahiye (PD-99)"]),
        ],
    },
    "opening_stock": {
        7: [
            (["Who", "`Only the Owner enters opening stock`"], ["Kaun", "`Only the Owner enters opening stock`"]),
            (["When", "No month locked and `opening_stock_closed` off"],
             ["Kab", "Koi month locked na ho aur `opening_stock_closed` off"]),
            (["Numbers", "Lot, beam and than numbers must be unused"], ["Numbers", "Lot, beam, than number naye hon"]),
            (["Lines", "`add at least one line`"], ["Lines", "`add at least one line`"]),
            (["Cost 0", "Means unknown; not valued"], ["Cost 0", "Matlab na maloom; value mein nahi"]),
        ],
        12: [
            (["Opening waste with Owner = Client", "Booked as Own (F6)", "[R]"],
             ["Opening waste Owner = Client", "Own ke naam book (F6)", "[R]"]),
            (["Beam already on a loom", "Enter here, then Beam Loading", "[S]"],
             ["Beam pehle se loom par", "Yahan likhein, phir Beam Loading", "[S]"]),
            (["Wrong entry already used", "Cancel expected to be refused", "[NV]"],
             ["Ghalat entry istemal ho chuki", "Cancel refuse hona chahiye", "[NV]"]),
        ],
        15: [
            (["A new field on lots, beams or thans", "The matching opening tab and server function"],
             ["Lots, beams, thans ka naya field", "Us ka opening tab aur server function"]),
            (["Closing rules", "Month Lock and Settings"], ["Band hone ke rules", "Month Lock aur Settings"]),
        ],
    },
}
HEADS = {7: CALC_H, 8: FLOW_H, 12: EDGE_H, 15: CHG_H}

STATUS = {
    "en": (["Area", "State"], ["Source read", "Yes [S]"], ["Run on a local database", "Parts tagged [R] above"],
           ["Server, other roles, large data", "Not verified"], ["Fully Verified", "**No**"]),
    "hi": (["Cheez", "Haalat"], ["Source parha", "Haan [S]"], ["Local database par chalaya", "Upar [R] wale hisse"],
           ["Server, doosre roles, bara data", "Verify nahi hua"], ["Fully Verified", "**Nahi**"]),
}

for key, sections in DATA.items():
    for i, lang in enumerate(("en", "hi")):
        blocks = [f"=== {n}\n" + table(HEADS[n][i], [r[i] for r in rows]) for n, rows in sorted(sections.items())]
        blocks.append("=== 16\n" + table(STATUS[lang][0], STATUS[lang][1:]))
        (OUT / f"inventory.{key}.{lang}.add").write_text("\n".join(blocks) + "\n", encoding="utf-8", newline="\n")
print(len(DATA) * 2, "files")
