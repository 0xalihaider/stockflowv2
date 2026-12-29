# Stock places and cloth stages

A **place** is where goods are in the books. There are 13.

| Place | Holds | Unit | Goods come in by | Goods go out by |
|---|---|---|---|---|
| Tana store | Warp yarn | Pounds | Bora Entry, returned from sizing, use change, beam-end yarn | Sizing Input, supplier return, client return, use change, Other Sales |
| Bana store | Weft yarn | Pounds | Bora Entry, use change, waste reused | Daily Production, Bana Issue, returns, use change, Other Sales |
| At sizing | Our yarn at the sizing unit | Pounds | Sizing Input | Sizing Output |
| Beams ready | Beams that wait for a loom | Beams | Sizing Output, Direct Beam Receipt, client beams | Beam Loading |
| On loom | Tana left on beams on looms | Tana meters | Beam Loading | Daily Production, Beam Finished |
| Bana on loom | Bana given to a loom and not yet used | Pounds | Daily Production, Bana Issue | Doffing, Beam Finished |
| Grey cloth | Cloth from the loom | Meters | Doffing, returns | Processing, packing, sale, than tools |
| At processor | Cloth at a printer or packer | Meters | Send for Processing | Receive from Processing |
| Printed | Printed or other processed cloth | Meters | Receive, unpack | Send again, packing, sale |
| Packed | Packed goods | Pieces, packs, cartons or bales | Receive, in-house packing | Sale, unpack |
| Fents | Short or damaged pieces | Meters | Receive, packing, than tools | Sale |
| Sold, awaiting dispatch | Invoiced goods still in the factory | Meters, pieces or Pounds | Sale, job work delivery | Dispatch Gatepass |
| Waste | Waste yarn by type | Pounds | Sizing, Beam Finished | Waste Disposal, Other Sales |

Six waste types exist in the program: sizing, bana, beam ends, loom sweep, processing loss and cloth cut. Only the first
three can be counted in a Stock Adjustment or entered as opening stock.

**Processing loss is not a place.** The lost meters leave the book when the issue is closed.

## Owner: ours or the client's

Every movement has an owner. In **job work** we weave yarn that belongs to a client. Client yarn and cloth are in the same
places but with the owner *client*. They have no value in our books and cannot be sold. Use the owner filter on stock
screens. Waste is always our own, except where a client's waste is given back.

## Which items are followed one by one

| Item | Followed by |
|---|---|
| Yarn | Lot number |
| Beam | Beam number |
| Grey cloth | Than number |
| Printed, packed, fents | Lot number. The ending `-B` is rejected cloth, `-F` is fents |
| Waste | Type, and the lot or beam it came from |

## Three easy mistakes

1. **On loom is in tana meters**, not cloth meters. With 8% crimp, 648 tana meters make 600 m of cloth.
2. **Woven is not doffed.** Cloth becomes stock at Doffing. Daily Production only uses up the beam.
3. **Sold is not dispatched.** With the Dispatch Gatepass feature on, sold goods are still in the building and still in the
   book. With it off, they leave at the invoice.

## Source and verification

- `services/inventory/stock.py`: `PLACES`, `WASTE_SOURCES`; `services/ops/inventory.py`: `ADJUST_PLACES`.
- **Verified:** all 13 places received goods in the demo runs.
