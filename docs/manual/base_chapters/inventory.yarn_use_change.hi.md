#### 1. Business purpose
Lot warp (Tana) ya weft (Bana) ke liye khareeda jata hai. Kabhi factory ko us ka kuch hissa doosre kaam mein lena
parta hai. Yeh entry wazan dono stores ke darmiyan le jati hai aur lot ki pehchan aur owner wohi rakhti hai.

#### 2. Screens [U]
![Yarn Use Change](screenshots/inv_yarn_use_change.png)
![Saved entry](screenshots/inv_yarn_use_change_entry.png)
![Detail View](screenshots/inv_yarn_use_change_detail.png)
![Dropdown](screenshots/inv_yarn_use_change_dropdown.png)

#### 3. Step-by-step workflow
**Aap kya karna chahte hain:** lot ka kuch yarn doosre store ke liye dastiyab karna.

**Shuru karne se pehle:** lot number, wazan aur wajah.

1. **Date.**
2. **Lot** — lot chunein.
3. **Move to** — Tana store ya Bana store. "From" store doosra hota hai, is liye poocha nahi jata.
4. **Quantity (Pounds)** — "from" store mein lot ke balance se zyada nahi.
5. **Reason** — zaroori, kyun ke warp aur weft yarn hamesha adal badal nahi ho sakte.
6. **Save.**

**Save ke baad:** number YU-001; do movements: purane store mein minus, naye mein plus. Ab lot wahan chuna ja
sakta hai jahan naye store ke lots istemal hote hain (maslan Tana mein gaya Bana lot sizing ja sakta hai) [S].
Yarn Stock ka *Use Change* column dono stores ka net asar dikhata hai.

**Amli misaal** [R]: B-032 ke 20 Pounds Tana mein, "Short of warp" → Bana store −20, Tana store +20.

**Exceptions** [R]
- *"change_reason: required"*
- *"Pounds: only 295.00 Pounds of this lot are in the Bana store"*

**Edit ya cancel:** entry kholein; reason dein; Save, ya Cancel entry. Ghair istemal shuda move ka cancel qabool
hua [R]. Moved yarn istemal ho chuka ho to app se inkaar ki tawaqqo hai [NV].

**Add line:** nahi; har entry ka ek lot.

#### 4. Fields [S]
| Field | Kaise | Rules |
|---|---|---|
| Date | Manual | |
| Lot | Dropdown | Required |
| Move to | Dropdown | Default Tana store |
| Quantity (Pounds) | Manual | 0 se upar, "from" store se zyada nahi |
| Reason | Manual | Required |

#### 5. Buttons aur actions
Save, New, Cancel entry, list tools [U].

#### 6. Business logic [S]
Owner aur owner party lot se aate hain, is liye client yarn client ka hi rehta hai. Entry lot ko naye store mein
qabil-e-istemal bhi banati hai (`used_as`).

#### 7. Dependencies aur change impact
Yarn Stock, Sizing Input, Daily Production, Bana Issue, Waste reuse, Stock Adjustment.

#### 8. Errors aur exceptions
Section 3 dekhein.

#### 9. Technical mapping
`SPECS["use_change"]`, `UseChangePage`; `services/ops/than_tools.py` (`UseChange`); server
`private.doc_use_change`. Permission `inventory.yarn_use_change`.

#### 10. Testing
`tests/test_ops_inventory.py` pass [R].

#### 11. Findings
Koi nahi.

#### 12. Needs Verification [NV]
Moved yarn istemal hone ke baad cancel; client lot; server upload.
