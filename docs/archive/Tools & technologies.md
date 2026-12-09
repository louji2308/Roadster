Superseded by PLAN.md and TODO.md (8 Dec 2026); kept for reference.

# Roadster - Tools and Technologies

> Superseded in part by `PLAN.md` (8 Dec 2026). AWS is not used (PLAN D-02). This file is rewritten as `docs/VALIDATION.md` and `docs/ARCHITECTURE.md` in P6.

Role of this file: every tool, why it is chosen, how NHAI's data stays confidential, what it costs, and how the stack answers the Hackathon terms. Idea: `Idea.md`. Design: `Architecture.md`.

Evidence tags: [P] primary, [S] secondary, [V] vendor-run, [I] our inference. R1–R28 are listed in `Idea.md`; R29–R37 at the end of this file.

---

## 1. Principles behind every choice
- **Sealed by default.** Build and sealed zones separated.
- **No managed AI services.** The sample never goes to another processor's AI.
- **Open and self-hosted.** Open-source libraries and open-weight models.
- **CPU-first, GPU on demand.** Most inputs are digital; the GPU is an accelerator, not the foundation.
- **Code decides, models read.** Values come from source tokens and arithmetic is exact. No model decides compliance, arithmetic, severity or precedence.
- **Containers that run anywhere.** Same images on AWS, a team machine, or NHAI-owned or other empanelled infrastructure.
- **Controls cheap enough to switch on from day one.**
- **Infrastructure as code.** The whole environment can be created and destroyed in minutes.

---

## 2. Document extraction tools

| Tool | Role | Why this choice | Licence (verify) | Runs on |
|---|---|---|---|---|
| pdfplumber, pdfminer.six, pypdfium2 | Vector text with coordinates, lines, curves; page rendering | Mature; reads the real characters in digital PDFs, so numbers are copied and not guessed | MIT, BSD or Apache family | CPU |
| Camelot (lattice) | Ruled tables from Word-exported schedules | Line-based extraction handles ruled tables well (F10) | MIT | CPU |
| Docling (docling-layout-heron + TableFormer, about 43M layout model plus table model) | Merged cells, layout classes; fallback | Structured output preserves spans (F10); mature (2025) | MIT code, Apache weights per the dossier | CPU |
| PP-OCRv6 Medium (34.5M) | Text detection and recognition on raster or outlined text | Small, runs on CPU; released June 2026 [R31]; fallback PP-OCRv5 | Apache-2.0 | CPU |
| Tesseract 5 | Independent second OCR read | Mature; gives a second, independent read for numbers | Apache-2.0 | CPU |
| PaddleOCR-VL-1.8 (PP-DocLayoutV4 plus 0.9B recogniser, about 1.0B), optional | Hard raster pages and cross-page tables | Used for hard raster tables only; new (3 Dec 2026) [R31]; fallback PaddleOCR-VL-1.6 or Docling | Check model card | CPU or L4 |
| openpyxl | Curve workbook and cost workbook | Reads structured data and formulas directly; no vision model needed | check | CPU |
| python-pptx | Presentation slides | Direct reading of PPTX | check | CPU |
| zipfile + XML parser | Alignment KMZ | Standard parsing of KML | standard library | CPU |
| LibreOffice (sandboxed, macros off) | Workbook recalculation | Compare cached against recomputed values safely | check | CPU |

OCR is used only where there is no text layer; every OCR-derived value is flagged and re-read before it can support a Critical finding.

Note: PaddleOCR-VL's headline scores are on general document benchmarks, not engineering schedules or CAD sheets; it is a parser, not a drawing reasoner. PP-OCRv6 and Tesseract remain the numeric reads, and every number needs a second read.

---

## 3. AI models

Every model sits behind one internal, OpenAI-compatible **model gateway**, so any model can be swapped without touching the engines. Licences are as reported on model cards or the team's dossier and must be re-checked before submission.

| Model | Size | Role | Runs on | Licence (verify) | Maturity | Fallback |
|---|---|---|---|---|---|---|
| VLM-S: Qwen3-VL-8B-Instruct | 8.8B dense | Reads drawing crops, legends and callout associations into schema-bound JSON | L4 24 GB (8-bit or 4-bit) or L40S | Apache-2.0 [R30] | Mature; widely deployed; GGUF and vLLM support | Qwen3-VL-4B, or Qwen2.5-VL-7B-AWQ |
| LLM-L: Qwen4-35B-A3B (**candidate, not a dependency**) | 35B mixture of experts, 3B active, plus 20B n-gram table | Unresolved cases, evidence-locked observation wording, complex sheets | L40S 48 GB, GGUF Q6_K through llama.cpp | Apache-2.0 [R29] | 4 Dec 2026, unproven | Qwen3.6-35B-A3B (same class, earlier release) or VLM-S |
| BGE-small-en-v1.5 | about 33M | Embeddings for provision memory | CPU | MIT | Mature | BM25 only |

**Why Qwen4 is only a candidate.** It is the most capable open multimodal candidate and the same weights could serve text and vision. But it is one day old (as of 5 Dec); sources disagree on active parameters (3B on the model card, about 3.8B in the launch blog); there is no official GPU guidance; the reviewer read advises waiting a few days [R29].

**Memory.** BF16 weights are 114 GB; only the llama.cpp GGUF route has published resident sizes (21.9 GB for Q4_K_M, 29.2 GB for Q6_K, with a 14–22 GB embedding table read lazily from disk) [R29]. Tested configuration: GGUF Q6_K on a 48 GB L40S instance with local NVMe; do not plan on a 24 GB L4 for this model.

### Our own trained models

| Model | Size | Job | Method | Trained on | Fallback |
|---|---|---|---|---|---|
| Header classifier | under 1 MB | Column header to canonical field | Character n-grams + linear model | Public NHAI/NHIDCL schedules, build zone | Synonym table |
| Entity matcher | parameters only | Same physical structure across documents | Fellegi–Sunter by EM (Splink, MIT) | Build zone | Rule-based match |
| Confidence calibrator | under 1 MB | Probability a finding is real | Logistic regression + isotonic | Seeded defects and hard negatives, build zone | Uncalibrated score |

All run on CPU. Never trained on the sample.

### Rules of model use
1. **Numeric provenance.** Any number in a model's output must also appear as a token in the vector text or OCR for that region; otherwise the claim is marked visual-only and cannot support a Critical or Major finding.
2. **Constrained output.** Every call returns JSON validated against a schema; invalid output is retried once, then discarded.
3. No tools, no network for any model.
4. No model decides compliance, arithmetic, severity or precedence.
5. Two independent reads for any value feeding a Critical finding.
6. **Deterministic reruns.** Extraction at temperature zero; results cached by input hash, model hash and prompt hash.
7. Reasoning mode only for investigation tasks such as proposing an alternative explanation, never for extraction.
8. Every finding records model name, version hash and prompt version.

### Bake-off (public and synthetic material only, never the sample)
- Candidates: Qwen3-VL-8B, Qwen3.6-35B-A3B, Qwen4-35B-A3B, and Qwen2.5-VL-7B-AWQ as baseline.
- Tasks: callout and dimension-string reading, legend and callout association, table-cell reading, JSON validity, numeric-provenance violations, latency and memory on the target instance.
- Thresholds are written before running. The smallest model that meets them is chosen; Qwen4 replaces VLM-S only if it beats it by a pre-declared margin and runs stably on the L40S. Choice frozen by noon on 6 Dec. [I]

---

## 4. Application, data and infrastructure

| Tool / service | Role | Why this choice |
|---|---|---|
| Docker Compose | Runs API, workers, Postgres on one node | Simplest for the hackathon; same images move to production |
| PostgreSQL | Database and durable, resumable job queue | One system for both; fewer moving parts |
| Amazon S3 | Object store | Customer-managed KMS key, Block Public Access, access only via VPC endpoint, versioning |
| AWS KMS | Encryption keys, per environment | We hold the keys |
| Amazon ECR | Private image registry with scanning | Images signed in the build zone |
| Secrets Manager / SSM parameters | Secrets | No secrets in code |
| VPC (private subnets, S3 gateway and interface endpoints for ECR, KMS, Logs, SSM, STS) | Network | No internet route |
| SSM Session Manager + MFA | Access | No SSH, no public IPs |
| React single-page app + PDF.js (Apache-2.0) | Officer workbench and source viewer | Served by the API container; shows source evidence |
| CloudTrail, VPC flow logs, GuardDuty, CloudWatch | Audit | Logs without document content |
| AWS Budgets, idle-stop Lambda, instance scheduler | Cost guard | Stops waste |
| Terraform | Infrastructure as code | One-command create and destroy |
| EC2 g6.xlarge (L4, 24 GB) | Small vision model and Paddle models | On demand, stopped when idle |
| EC2 g6e.xlarge (L40S, 48 GB) | Large model | On demand, stopped when idle |
| scikit-learn (BSD) | Classifier and calibrator | Small CPU models |
| SQLite (public domain) | Ledger and audit trail in the local component list; SQLite FTS5 is also an option for provision search | Very light; the AWS deployment uses PostgreSQL |
| BM25 + exact ID + optional embeddings | Provision retrieval | A few hundred provisions need no heavy vector stack (SQLite FTS5 or Postgres full-text plus in-memory index) |

**Why EC2 and not managed services:** the models need large local volumes and GPUs; a managed AI service would put the sample in another processor's hands; fewer services means fewer places for a mistake.

### What we avoid, and why
| Avoided | Reason |
|---|---|
| PyMuPDF, Ultralytics | AGPL or commercial licence traps |
| Hosted LLM, OCR or vector APIs | Sharing risk for the sample; public text only for prototyping |
| Bedrock, Textract, Comprehend, Rekognition, Transcribe, Translate, SageMaker | Denied by service control policy |
| Hosted GPU platforms (e.g. Modal) for the sample | Third-party sharing risk; public or synthetic material only |
| Spot capacity for the demo | Interruptible |
| NAT gateway | Egress path, plus hourly and per-gigabyte charges [I] |
| A GPU-dependent or chat-first product | Dropped by design |

A **licence manifest** is prepared before submission; no dependency goes in without a recorded licence.

---

## 5. Confidentiality: how NHAI's data is protected

**The term.** The sample may not be shared, published or used for any other purpose [R1]. Any hosted model, OCR or storage service that receives a sample page is a sharing risk. Hosted services are for public or synthetic material only, and never in the shipped pipeline.

### Three environments
- **Build zone** (internet allowed, public items only): pulls open-weight models, packages and public schedules; trains the three small models on public and synthetic data; builds signed container images and a model-weights volume snapshot.
- **Sealed zone** (no internet, holds the sample): private subnets, no internet gateway, no NAT gateway, reached only through MFA-protected session tunnels. Receives images and the model snapshot from the build zone and nothing else.
- **Showcase** (internet-reachable behind login, synthetic data only): CPU-only workbench with a pre-computed synthetic run, so judges can try the product without any route to the sample.

Transfers flow build to sealed only. Nothing leaves the sealed zone except officer-approved exports.

### Twelve data-leak controls
1. Service control policies deny the managed AI services listed above and every region except Mumbai and Hyderabad, and deny disabling logging or deleting keys.
2. No egress path from the sealed VPC: no internet gateway, no NAT gateway, endpoint policies limited to our own buckets and images.
3. S3 hardening: Block Public Access, TLS-only, endpoint-only access, versioning, customer-managed key.
4. Key separation: application roles can decrypt; administrators who build the environment cannot.
5. No SSH, no public IPs; Session Manager with MFA; short named access list.
6. Models are boxed: no tools, no network, schema-constrained JSON; document text is treated as untrusted data so embedded instructions cannot steer the workflow.
7. Parsers are sandboxed: read-only filesystems, no network, resource limits and timeouts; macros disabled during recalculation.
8. Logs carry identifiers and hashes, never document content.
9. No training on the sample.
10. Model weights pinned by hash, scanned, loaded from a read-only volume.
11. Data lifecycle: retention schedule; after evaluation, delete objects and snapshots, schedule key deletion, record a destruction log.
12. Demos by screen share or recording from the sealed zone; judges' hands-on access goes to the Showcase.

### Authorisation gate and fallback (important)
The notice does not say whether private rented compute counts as sharing [R1]. AWS commits to keep content in the chosen region, not to access or use it without your agreement, and to let you hold your own keys [R35]; AWS India is MeitY-empanelled for Mumbai and Hyderabad [R34]. This is strong support, **but it does not answer NHAI's question.**

- Written confirmation from NHAI is required first.
- Until it arrives, nothing from the sample goes into the cloud.
- If there is no reply by the evening of 6 Dec, run the identical containers on a team-controlled machine; the architecture does not change. [I]

### Compliance notes
- **MeitY:** AWS India is empanelled for Mumbai (since 2017) and Hyderabad; MeitY advises government bodies to buy cloud only from empanelled providers, so production should follow that route [R34].
- **CERT-In (2022 directions):** keep ICT logs for a rolling 180 days within India and report cyber incidents within six hours; the sealed zone retains logs accordingly and names an incident contact [R36].
- **Personal data:** DPR packages can include landowner details from land-acquisition schedules; treat such fields as personal data in design and retention. [I]
- **Region:** Mumbai for processing, Hyderabad for recovery in production; both list the g6e family [R32].

---

## 6. Cost efficiency for the Government

### Why it is cost-efficient
- Open-source libraries and open-weight models; no vendor lock-in.
- CPU-first; GPU used only for flagged pages.
- Content-hash caching: an unchanged document is never re-read.
- Rules run on the ledger, not on PDFs: adding a rule costs no re-extraction.
- Per-page parallelism and queue-depth autoscaling from zero.
- The sample is small and mostly digital , so compute needs are modest.
- A new circular is a new registry entry with a date, not a code change.

### Prices
Mumbai on-demand figures from public price trackers, US dollars [R32]; confirm in the AWS Pricing Calculator.

| Item | Rate or estimate | Note |
|---|---|---|
| g6.xlarge (1 L4, 24 GB, 4 vCPU, 16 GiB) | about $0.97/h | Small vision model, Paddle models |
| g6e.xlarge (1 L40S, 48 GB, 4 vCPU, 32 GiB) | about $2.24/h; spot roughly $1.4/h, interruptible | Large model |
| g6e.4xlarge / g6e.8xlarge | about $3.61/h / $5.44/h | Only if the large model needs more CPU or RAM |
| CPU application node | about $0.2–0.3/h [I] | API, workers, Postgres |
| Always-on GPU, for comparison | g6e.xlarge about $1,630/month; g6.xlarge about $705 | Why scale-to-zero matters |

**Three-day hackathon budget [I]:** CPU node 72 h (about $15–22), small-model GPU 20 h (about $19), large-model GPU 12 h (about $27), storage, endpoints and logs (about $10–20). Total roughly **$70–120, about ₹5,000–10,000**, assuming the AWS quota is granted and the demo window is kept warm.

**Per-DPR cost [I]:** assume 0.5–1.5 GPU-hours and 1–2 CPU-hours for one DPR package: roughly **$1–4 per DPR**, well under the cost of one reviewer hour. This is a hypothesis; the first full run records the real figure in the cost benchmark.

**Cost controls:** budget alarms with stop actions; GPU idle-stop after 15 minutes; Spot only for batch re-runs; no NAT gateway; S3 lifecycle rules; tags on every resource; teardown script.

**Value at stake:** audits attribute ₹662.53 crore of change-of-scope spend on 23 NHAI PPP projects to deficient DPRs or feasibility reports [R11].

---

## 7. How the stack answers the Hackathon terms

| Term in the notice | How we meet it |
|---|---|
| Teams bear all expenses | Estimated ₹5,000–10,000, borne by the team |
| Sample used solely for the Hackathon; not shared or published | Sealed zone, twelve controls, no training on it, deletion with destruction log, no sample content in repository, docs, slides or commits |
| Sample not shared (cloud question) | **Open until NHAI confirms in writing**; fallback is a team-controlled machine |
| No right or preference in procurement | We claim none; the pilot path is a description of fit only |
| NHAI may cancel or disqualify | Acknowledged |

| Expected characteristic | Tool support |
|---|---|
| Evidence linking | Claim ledger stores document, page, box or cell; PDF.js shows the source |
| Severity classes | Editable policy file |
| No unsupported assertions | Numeric provenance rule; evidence verifier; registry-only clauses |
| Assist, not replace | No auto-action; exports marked for officer review |
| Not a general chatbot | No chat panel |

---

## 8. GPU quota and cold start
AWS lists the default quota for On-Demand G and VT instances as zero vCPUs, and only five vCPUs for standard instances [R33]. Request in Mumbai: 8 vCPUs for G and VT On-Demand and 16 vCPUs for standard On-Demand. Do not plan the demo around Spot. For cold start, bake model weights into a volume snapshot in the build zone, start the GPU node before judging and keep it warm through the demo.

---

## 9. References (R29–R37)
- R29 [S] Qwen4-35B-A3B coverage: https://freakyjolly.com/qwen4-35b-a3b-guide/ ; https://ai-tldr.dev/models/qwen4-35b-a3b/ ; https://cellcog.ai/blog/qwen4-35b-a3b/
- R30 [S] Qwen3-VL-8B-Instruct and Qwen3.6-35B-A3B lineage: https://www.modelscope.cn/models/qwen/Qwen3-VL-8B-Instruct.md ; https://huggingface.co/kerem266/Zerre-35B-A3B
- R31 [P/S] PaddleOCR-VL-1.8 and PP-OCRv6: https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.8 ; http://www.paddleocr.ai/main/en/index.html ; https://huggingface.co/blog/PaddlePaddle/pp-ocrv6?ref=thelgtm.dev
- R32 [V/S] AWS Mumbai GPU availability and prices: https://www.doit.com/compute/compute/aws/ap-south-1/g6.xlarge ; https://go.runs-on.com/instances/ec2/g6e ; https://instances.usage.ai/aws/ec2/g6e.xlarge ; https://trucost.cloud/instances/ec2/ap-south-1/g6e.4xlarge ; https://trucost.cloud/instances/ec2/ap-south-1/g6e.8xlarge
- R33 [P] AWS default instance quotas: https://docs.aws.amazon.com/ec2/latest/instancetypes/ec2-instance-quotas.html
- R34 [P] AWS MeitY empanelment: https://aws.amazon.com/compliance/MeitY/ ; https://aws.amazon.com/blogs/publicsector/accelerating-indias-digital-future-meity-empanels-aws-asia-pacific-hyderabad-region-government-workloads
- R35 [P] AWS Data Privacy FAQ: https://aws.amazon.com/ar/compliance/data-privacy-faq/ ; https://aws.amazon.com/es/compliance/data-privacy-faq/
- R36 [S] CERT-In 2022 directions: https://www.mondaq.com/india/security/1191962/an-overview-on-the-cert-in-cyber-security-directions-2022 ; https://www.internetsociety.org/resources/doc/2022/internet-impact-brief-india-cert-in-cybersecurity-directions-2022/

---

