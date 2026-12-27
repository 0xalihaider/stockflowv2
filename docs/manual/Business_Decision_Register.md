# StockFlow business decision register

Status on 27-12-2026. These points need a decision from the client or business. Nothing here has been decided by the
documentation work, and no application behaviour was changed. Hinglish copy: `Business_Decision_Register_Hinglish.md`.

Evidence tags: **[R]** run on a throwaway local database, **[S]** read in source code, **[U]** seen on screen, **[NV]**
not verified. None of these cases was run against the server. No business rule in this file is approved.

| ID | Subject | Decision status | Code change needed |
|---|---|---|---|
| PD-98 | Same supplier invoice number twice | Open | Only if the answer is warn or block |
| PD-99 (F1) | Editing an old Stock Adjustment | Open | Only if the answer differs from today's behaviour |
| F2 | Sold waste missing from *Sold lbs* | No decision needed: a defect to fix | Yes |
| F3 | Opening yarn in the Yarn Stock columns | Open | Yes, the columns do not add up |
| F4 | Status of thans that left stock | Open | Yes, the status word is wrong |
| F5 | Sold waste in the cloth Where-Is view | Open | Yes, the total mixes units |
| F6 | Owner of a client's opening waste | Open | Yes, the owner chosen is not stored |
| F7 | Two Opening Stock tabs numbered 3 | No decision needed: a label to fix | Yes, cosmetic |
| PD-82 | Two beams on a double-beam loom | Open, built with one beam per entry | Only if both warps weave one cloth |

## PD-98: duplicate supplier invoice

- **Current behaviour:** Bora Entry saves the same supplier and Invoice No again without a warning. Two payable bills and double the stock result.
- **Known evidence:** `INV-77` saved twice created BE-0001 and BE-0002, each with its own bill [R]. `invoice_no` is stored as text and never searched [S]. The bill takes the Bora number, so the supplier's number is not on the bill [S]. PRD rule SYNC-25 asks for a warning on the same supplier bill.
- **Possible business impact:** the supplier can be paid twice and yarn stock can be overstated.
- **Question (English):** When the same supplier's invoice number is entered again, should the app warn and allow it, block it, or accept it silently? Does one invoice ever arrive in several lorries that you enter separately?
- **Question (Hinglish):** Ek hi supplier ka wohi invoice number dobara likha jaye to app warning de kar save kare, bilkul rok de, ya khamoshi se qabool kare? Kya kabhi ek invoice ka maal kai lorries mein aata hai jise aap alag alag entry karte hain?
- **Implementation:** a warning or a block needs a check in the local service and in the server function. Entries already duplicated need a manual review.
- **Related:** Purchase Bill warns on supplier, amount and day, not on the invoice number [S].

## PD-99 (defect F1): editing an old Stock Adjustment

- **Current behaviour:** saving an edit recalculates the difference against today's stock, even when only the reason text changed.
- **Known evidence:** an adjustment with difference -2 lbs was edited after 5 lbs had been added to the lot. The difference became -7 lbs and the later 5 lbs were removed [R]. `StockAdjustment.build` reads the current balance on every save [S]. Server behaviour on the same edit is [NV].
- **Possible business impact:** a wording correction can silently change stock.
- **Question (English):** When an old adjustment is edited, should the original counted difference stay, should the app recalculate against today's stock after showing a warning, or should editing be blocked so that a new adjustment is made?
- **Question (Hinglish):** Purani adjustment edit karte waqt asal ginti wala farq wohi rahe, warning dikha kar aaj ke stock se dobara nikle, ya edit band ho aur nayi adjustment banani pare?
- **Implementation:** keeping the difference or blocking needs changes in the local service, the screen and the server function.
- **Until decided:** do not edit old adjustments; make a new one.

## F2: waste sold through Disposal is missing from Sold lbs

- **Current behaviour:** waste sold with action Sell is not counted in *Sold lbs* on Waste Stock. *Balance* is right.
- **Known evidence:** after selling 1 lb, sizing waste showed Received 12.19 (real 13.19) and Sold 0.00 [R]. `waste_by_source` counts only source `waste_sale`; the Sell action posts source `sale` [S].
- **Possible business impact:** waste sales and waste received are under-reported.
- **Question:** none. The column should include the sale; the client only needs to agree to the fix.
- **Implementation:** yes, in the stock query.

## F3: opening yarn has no column in Yarn Stock

- **Current behaviour:** yarn entered through Opening Stock is in *Balance lbs* but in no movement column.
- **Known evidence:** lot OP-T1 showed Received 0.00 and Balance 200 [R]. The query has no column for source `opening`, nor for `sale`; the sale case was not run [S][NV].
- **Possible business impact:** a row cannot be explained from its own columns.
- **Question (English):** Should opening yarn and sold yarn each have their own column, or be counted inside *Received lbs* and another existing column?
- **Question (Hinglish):** Opening yarn aur beche gaye yarn ke apne alag column hon, ya *Received lbs* aur kisi maujooda column mein gine jayein?
- **Implementation:** yes, in the stock query and the column list. Balances are already correct.

## F4: processed, split and fent thans show "Adjusted out"

- **Current behaviour:** a than that is still at a processor shows *At processor* [S]. Once it has come back from processing, or was split or marked fent, it shows *Adjusted out*.
- **Known evidence:** TH-0001, TH-0007 and TH-0008 showed it with no adjustment made [R]. `than_status` checks for a balance at the processor, then sale and delivery; anything else falls back to *Adjusted out* [S].
- **Possible business impact:** staff may believe stock was written off by hand.
- **Question (English):** Which status words should these thans show? Suggested choices to confirm or replace: "Processed", "Split", "Fent" (*At processor* already exists).
- **Question (Hinglish):** In thans ka status kin alfaz mein dikhe? Tasdeeq ya tabdeeli ke liye tajweez: "Processed", "Split", "Fent" (*At processor* pehle se hai).
- **Implementation:** yes, in the status calculation. Meters are already correct.

## F5: sold waste appears in the cloth Where-Is view

- **Current behaviour:** waste that is sold but not yet dispatched appears as a row with no quality, and its pounds are added to *Sold Awaiting Dispatch* beside meters and pieces.
- **Known evidence:** 1 lb appeared in that column [R][U]. `where_is` includes every movement at that place [S].
- **Possible business impact:** the total cannot be read as cloth.
- **Question (English):** Should sold waste be left out of the cloth view, or shown separately with its own unit?
- **Question (Hinglish):** Bika hua waste kapre ke view se hata diya jaye, ya apni unit ke saath alag dikhaya jaye?
- **Implementation:** yes, in the view query. Stored data is correct.

## F6: a client's opening waste is booked as Own

- **Current behaviour:** the Waste tab of Opening Stock accepts Owner = Client, then stores the waste as Own.
- **Known evidence:** stored owner was own [R]. `OpeningWaste.rows` posts the movement without the owner [S].
- **Possible business impact:** client property is shown as ours and could be sold.
- **Question (English):** Can a client's waste exist on the starting day? If yes, it must be stored under that client; if no, the Client choice should be removed from this tab.
- **Question (Hinglish):** Kya shuru ke din kisi client ka waste para ho sakta hai? Agar haan to usi client ke naam save hona chahiye; agar nahi to is tab se Client ka option hata dena chahiye.
- **Implementation:** yes, either way. Already saved opening waste entries need a review.

## F7: two Opening Stock tabs are numbered 3

- **Current behaviour:** the tabs *3. Grey Cloth* and *3. Printed, Packed, Fents* share the number 3.
- **Known evidence:** tab labels in `ui/pages/operations.py` [S]; seen on screen [U].
- **Possible business impact:** minor confusion in training.
- **Question:** none.
- **Implementation:** yes, a label change.

## PD-82: two beams on a double-beam loom

- **Current behaviour:** a loom marked double-beam can carry two beams. Every production entry and every than belongs to one of them, and the screen asks which [S].
- **Known evidence:** `services/ops/weaving.py` asks "this loom has two beams; choose one" [S]. The PRD does not say whether the two warps weave one cloth or two. Not run in the documentation scenarios [NV].
- **Possible business impact:** if both warps weave one cloth, warp consumption is taken from one beam only, so the meters left on the two beams, Beam Finished wastage and cost are wrong.
- **Question (English):** On your double-beam looms, do the two beams weave one cloth together (warp used from both for the same meters), or two separate cloths?
- **Question (Hinglish):** Aap ke double-beam loom par dono beam mil kar ek kapra bunte hain (ek hi meters ke liye dono se tana lagta hai), ya do alag kapre?
- **Implementation:** none for two separate cloths. One shared cloth needs changes to Daily Production, Doffing and Beam Finished, both local and server.
