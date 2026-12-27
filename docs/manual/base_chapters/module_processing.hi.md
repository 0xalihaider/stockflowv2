**Saboot ke tags:** [R] aarzi database par chala kar dekha (`tools/docs_processing.py`), [S] source code mein parha,
[U] screen par dekha, [NV] Needs Verification.

#### Module ka taaruf
Processing grey kapre ko printed ya packed kapra banata hai, bahar ke processor par ya factory ke andar.

```mermaid
flowchart LR
  G[Grey thans] --> PI[Send for Processing] --> PR[Receive from Processing] --> PL[Printed or packed lots]
  G --> IP[In-house Packing] --> PK[Packed lots and fents]
  PL --> IP
  PK --> UP[Unpack / Re-process]
  PI -.still out.-> SP[Stock at Processors]
```

Save, edit, cancel aur sync Operations wale tareeqe se chalte hain. `processing` switch poora module chhupata hai;
`in_house_packing` sirf In-house Packing. [S]
