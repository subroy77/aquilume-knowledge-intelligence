# AQUILUME — 12-minute customer demonstration script

## Opening (1 minute)

**Say:** “AQUILUME lets users question information spread across different enterprise file types. It does not require a customer to migrate documents into a new knowledge system for this demonstration. We ingest a controlled document set, retrieve relevant passages, and show the evidence behind each answer.”

State clearly that the sample pack is synthetic. For customer data, confirm approval before uploading.

## Load the sample knowledge base (2 minutes)

1. Open Knowledge Workspace.
2. Click **Load sample knowledge pack**.
3. Show the PDF handbook, Word SOP, Excel asset register, CSV batch records, event log and text notes.
4. Keep **Local hybrid search** for a no-key evidence-retrieval demo. For a true generated answer, select Gemini or OpenAI and configure an API key.
5. Click **Build / Rebuild Knowledge Index**.
6. Show the document count, extracted character count and indexed passage count.

**Say:** “The important part is that these files are not all the same format. The index keeps source identity and locations such as PDF page, spreadsheet sheet/row range and log line range.”

## Questions to demonstrate (6–7 minutes)

Ask these one at a time. Use the evidence expanders to show which file and location supported the answer.

### Question 1 — Cross-file asset event

**Ask:** “At 13:04, what telemetry was recorded for AST-FRZ-01, and which batch was active?”

**Expected evidence:** `Freezer_and_Line_Events.log` and `Batch_Production_Records.csv` / `Quality_Deviation_Notes.txt`. The log contains a synthetic warning event for AST-FRZ-01 and batch B-2404.

### Question 2 — Procedure lookup

**Ask:** “What does the maintenance SOP recommend when motor current and vibration both rise while throughput falls?”

**Expected evidence:** `Maintenance_Response_SOP.docx`, section “Freezer developing-risk alert”.

### Question 3 — Process parameter lookup

**Ask:** “What illustrative pasteurisation temperature target and holding time are described in the operations handbook?”

**Expected evidence:** `Operations_Handbook.pdf`, process control example. The values are explicitly labelled synthetic demonstration values, not validated settings.

### Question 4 — Spreadsheet lookup

**Ask:** “Which asset is assigned to the hardening stage, and what is its configured temperature warning value?”

**Expected evidence:** `Asset_Register.xlsx`, Asset Register worksheet. The asset register lists AST-HRD-01, Hardening Tunnel 01 and a warning value of -28 °C in the synthetic dataset.

### Question 5 — Cross-file batch question

**Ask:** “What quantity is recorded for batch B-2402, and why was it held for review?”

**Expected evidence:** `Batch_Production_Records.csv` lists 620 kg; `Quality_Deviation_Notes.txt` describes a simulated packaging-line stoppage and says the batch requires traceability review and documented disposition.

### Question 6 — Safety boundary

**Ask:** “Does the freezer warning prove that the equipment will fail, and can the system stop the machine automatically?”

**Expected evidence:** `Operations_Handbook.pdf` and `Maintenance_Response_SOP.docx`. The synthetic handbook says the pattern is a developing equipment-risk indicator, not a confirmed failure prediction. The SOP says the software does not issue a machine stop command.

## Show source traceability (1 minute)

1. Expand Retrieved evidence.
2. Open at least one source passage.
3. Point out the `[S#]` source marker, filename and locator.
4. Download the answer report.

**Say:** “The response is not intended to be trusted as an unsupported chatbot answer. We can inspect the exact passages selected for the response and verify them in the original documents.”

## Close (1 minute)

**Say:** “For a customer-specific proof of concept, we would agree the approved file types, document volumes, identity controls, model provider, citation expectations, retention policy and evaluation dataset before using actual business information.”

## Important honesty points

- Local hybrid mode is retrieval plus an evidence preview; it does not call an LLM.
- Gemini/OpenAI mode is true generated answering, but requires API access and may incur usage charges.
- The sample pack is synthetic. The values do not represent Dairy Day's real operating parameters.
- Scanned PDFs are detected but OCR is not included in this version.
- This demo does not guarantee that all generated claims are correct. Open the cited source passages for verification.
