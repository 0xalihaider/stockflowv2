**Evidence tags:** [R] run on a throw-away database (`tools/docs_processing.py`), [S] read in source code,
[U] seen on screen, [NV] Needs Verification.

#### Module overview
Processing turns grey cloth into printed or packed cloth, at an outside processor or in the factory.

```mermaid
flowchart LR
  G[Grey thans] --> PI[Send for Processing] --> PR[Receive from Processing] --> PL[Printed or packed lots]
  G --> IP[In-house Packing] --> PK[Packed lots and fents]
  PL --> IP
  PK --> UP[Unpack / Re-process]
  PI -.still out.-> SP[Stock at Processors]
```

Saving, editing, cancelling and sync work as described under Operations. Switch `processing` hides the module;
`in_house_packing` hides In-house Packing. [S]
