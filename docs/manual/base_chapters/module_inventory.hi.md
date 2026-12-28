### Inventory: poora module ek kahani mein

Inventory module ek sawal ka jawab deta hai: **hamare paas kya hai, kahan hai, aur kis ka hai?**

App koi "current stock" number save nahi karta jise koi type karke badal sake. Operations, Processing, Sales ya
Inventory ki har entry **stock movements** likhti hai: plus ya minus quantity, kisi jagah par, kisi owner ke liye.
Stock screen un movements ka total hai (rule INV-01). Is liye agar koi figure ghalat lage to **Stock Movement
History** dikhati hai ke kis entry ne wo banaya.

Stock in **jagahon (places)** par ho sakta hai: Tana store, Bana store, At sizing, Beams ready, On loom, Bana on
looms, Grey cloth, At processor, Printed, Packed, Fents, Sold awaiting dispatch, Waste.

**Owner**: "Own", ya job work client. Client ka stock hamari building mein hai magar hamari property nahi.

#### Do qism ki screens
| Qism | Screens | Kaam |
|---|---|---|
| Views (read only) | Stock Summary, Yarn Stock, Beam Stock, Cloth Stock, Waste Stock, Stock Movement History | Figures dikhati hain; kuch nahi badalti |
| Entries (stock badalti hain) | Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment, Opening Stock | Entries save, edit aur cancel |

#### Kaunsi entry istemal karein
| Aap chahte hain | Istemal karein |
|---|---|
| Software shuru karte waqt maujooda stock dalna | Opening Stock |
| Waste nikalna ya dobara istemal karna | Waste Disposal |
| Than ka grade badalna, kaatna, ya rag mark karna | Than Tools |
| Tana yarn ko Bana mein, ya ulta, istemal karna | Yarn Use Change |
| Book ko physical count ke mutabiq theek karna | Stock Adjustment |

#### Kaun kya kar sakta hai (built-in roles)
| Screen | Owner | Manager | Accountant | Viewer |
|---|---|---|---|---|
| Read-only views | View | View | View | View |
| Than Tools, Yarn Use Change | Add, view, edit, cancel | Add, view | View | Access nahi |
| Stock Adjustment, Opening Stock | Add, view, edit, cancel | Access nahi | View | Access nahi |
| Waste Disposal | Add, view, edit, cancel | Add, view | Add, view, edit | View |

Source: `domain/permissions.py` [S]. Owner inhein badal sakta hai. Sirf Owner ki screens chalayi gayin; Stock
Adjustment aur Opening Stock par Manager ka inkaar runtime par confirm hua [R].

#### Evidence tags
[R] app ka code throw-away database par chala kar verify kiya (`tools/docs_inventory.py`); [S] source mein parha;
[U] screen par dekha; [NV] Needs Verification.

#### Is module ki findings, ek jagah
| # | Finding | Asar | Evidence |
|---|---|---|---|
| F1 | Saved Stock Adjustment edit karne par difference aaj ke stock se dobara calculate hota hai (PD-99) | Sirf alfaz badalne se bhi stock badal sakta hai | [R] |
| F2 | Disposal se becha gaya waste "Sold Pounds" column mein nahi aata | "Sold Pounds" 0 dikhata hai aur "Received Pounds" bechi hui quantity jitna kam | [R][S] |
| F3 | Opening yarn ka Yarn Stock mein koi column nahi | Balance sahi hai, magar columns ka jor us ke barabar nahi | [R][S] |
| F4 | Processed, split ya fent mark kiye gaye thans ka status "Adjusted out" aata hai | Status gumrah karta hai; meters sahi hain | [R][S] |
| F5 | Where-Is mein bina quality wali row aati hai aur waste Pounds "Sold Awaiting Dispatch" mein gine jate hain | Ek total mein Pounds, meters aur pieces mil jate hain | [R][U] |
| F6 | Opening Waste Owner = Client qabool karta hai magar waste Own book karta hai | Client ka waste hamara dikhta hai | [R][S] |
| F7 | Opening Stock mein do tabs ka number "3." hai | Sirf dikhawat | [U] |

Documentation ke dauran application ka koi behaviour nahi badla gaya.
