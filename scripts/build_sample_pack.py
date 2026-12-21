from pathlib import Path
import csv, json, zipfile, io
import fitz
from docx import Document
from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'sample_data'
OUT.mkdir(exist_ok=True)

# All values, limits, asset IDs and records below are synthetic demonstration data.
manual = '''NORTHSTAR FROZEN FOODS — OPERATIONS HANDBOOK\nDEMO DATA — NOT A VALIDATED FOOD-SAFETY PROCEDURE\n\n1. PROCESS OVERVIEW\nThe illustrative frozen-dessert line contains ingredient mixing, pasteurisation, homogenisation, ageing, continuous freezing, filling, hardening and finished-goods cold storage. Every production batch receives a unique batch identifier. Operators record process transitions and deviations against the batch ID.\n\n2. PASTEURISATION CONTROL EXAMPLE\nFor this demonstration only, the configured reference target is 82.0 °C and the illustrative minimum holding time is 25 seconds. These values are not operating instructions, legal limits, or a substitute for a site-validated HACCP plan. A deviation should create an event linked to the batch and require review by authorised quality personnel. The software must not release or reject product automatically.\n\n3. HOMOGENISATION\nThe virtual homogeniser record includes pressure, motor current and running state. A pressure reading outside the site-configured range should be reviewed with the equipment OEM and process owner. A pressure deviation alone does not prove product defect.\n\n4. AGEING\nAgeing is represented using tank temperature and elapsed holding time. The site process owner must configure the validated operating envelope.\n\n5. FREEZING\nThe virtual freezer telemetry includes product outlet temperature, motor current, vibration and throughput. A rising current trend together with rising vibration and falling throughput is treated as a developing equipment-risk indicator. It is not a confirmed failure prediction.\n\n6. FILLING AND PACKAGING\nPackaging line performance is represented by units per minute, reject count and upstream/downstream buffer levels. A sustained fall in packaging rate while upstream production continues can lead to accumulation and line interruption.\n\n7. HARDENING AND COLD STORAGE\nThe prototype tracks zone temperature, door-open events and excursion duration. A simulated temperature excursion should be associated with the product lots and storage location that were present during the event. Quality personnel determine product disposition.\n\n8. INCIDENT RESPONSE\nEvery event should contain: event ID, timestamp, affected asset or process stage, batch/lot association where known, observed values, configured limits, evidence, recommended operator review, acknowledgement status and resolution notes. All generated risk scores are decision-support indicators, not certified safety determinations.\n'''
(OUT/'Operations_Handbook.pdf').write_bytes(b'')
doc = fitz.open()
page = doc.new_page()
page.insert_textbox(fitz.Rect(50, 50, 550, 780), manual, fontsize=10, fontname='helv', lineheight=1.35)
doc.save(OUT/'Operations_Handbook.pdf')
doc.close()

word = Document()
word.add_heading('Maintenance and Quality Response SOP — Demonstration Copy', 0)
word.add_paragraph('Synthetic training document for AQUILUME demonstration. Not an approved site procedure.')
word.add_heading('Freezer developing-risk alert', level=1)
word.add_paragraph('When motor current and vibration both rise above their configured warning baselines while throughput falls, the system creates an Asset Condition Review event. The shift technician should verify the sensor readings, inspect the equipment according to the approved OEM procedure, and record findings. The application does not issue a machine stop command.')
word.add_heading('Batch process deviation', level=1)
word.add_paragraph('When a process parameter crosses a configured limit, associate the event with the active batch and preserve the event timeline. Notify the authorised quality role. Do not infer that a batch is unsafe based solely on a software alert.')
word.add_heading('Packaging flow imbalance', level=1)
word.add_paragraph('Compare upstream release rate, packaging rate and buffer occupancy. If the mismatch persists, alert the line lead to check the packaging station and confirm the actual cause. Record the duration and estimated affected quantity.')
word.add_heading('Incident closure', level=1)
word.add_paragraph('Closure requires an operator acknowledgement, recorded action, observed resolution and optional supervisor review. Keep the original sensor observations and event timestamps available for audit.')
word.save(OUT/'Maintenance_Response_SOP.docx')

wb = Workbook()
ws = wb.active
ws.title = 'Asset Register'
ws.append(['Asset ID','Process Stage','Asset Name','Parameter','Baseline','Warning Limit','Unit','Owner'])
rows = [
 ['AST-MIX-01','Mixing','Mixing Tank 01','temperature',7.0,10.0,'°C','Production'],
 ['AST-PAS-01','Pasteurisation','Pasteuriser 01','temperature',82.0,80.0,'°C','Quality'],
 ['AST-HOM-01','Homogenisation','Homogeniser 01','pressure',150.0,170.0,'bar','Production'],
 ['AST-AGE-01','Ageing','Ageing Tank 01','temperature',4.0,6.0,'°C','Production'],
 ['AST-FRZ-01','Freezing','Continuous Freezer 01','motor_current',8.0,10.5,'A','Maintenance'],
 ['AST-FIL-01','Filling','Filler 01','throughput',120.0,100.0,'units/min','Production'],
 ['AST-HRD-01','Hardening','Hardening Tunnel 01','temperature',-32.0,-28.0,'°C','Utilities'],
 ['AST-CST-01','Cold Storage','Cold Room 01','temperature',-22.0,-18.0,'°C','Warehouse'],
]
for r in rows: ws.append(r)
ws2 = wb.create_sheet('Process Map')
ws2.append(['Sequence','Stage','Upstream','Downstream','Batch Tracking'])
for r in [
 [1,'Mixing','Ingredients','Pasteurisation','Yes'],[2,'Pasteurisation','Mixing','Homogenisation','Yes'],
 [3,'Homogenisation','Pasteurisation','Ageing','Yes'],[4,'Ageing','Homogenisation','Freezing','Yes'],
 [5,'Freezing','Ageing','Filling','Yes'],[6,'Filling','Freezing','Hardening','Yes'],
 [7,'Hardening','Filling','Cold Storage','Yes'],[8,'Cold Storage','Hardening','Dispatch','Yes']]: ws2.append(r)
wb.save(OUT/'Asset_Register.xlsx')

with (OUT/'Batch_Production_Records.csv').open('w', newline='', encoding='utf-8') as f:
    w=csv.writer(f)
    w.writerow(['batch_id','product','flavour','start_time','quantity_kg','current_stage','status','storage_zone'])
    w.writerows([
      ['B-2401','Vanilla Tub 500ml','Vanilla','2026-12-15 08:00',850,'Hardening','In Process','HT-01'],
      ['B-2402','Chocolate Cup 100ml','Chocolate','2026-12-15 09:30',620,'Filling','In Process','N/A'],
      ['B-2403','Mango Stick 70ml','Mango','2026-12-15 10:45',430,'Cold Storage','Stored','CR-02'],
      ['B-2404','Strawberry Cone','Strawberry','2026-12-15 12:15',510,'Freezing','In Process','N/A'],
      ['B-2405','Butterscotch Tub 1L','Butterscotch','2026-12-15 13:00',900,'Ageing','In Process','N/A'],
    ])

log = '''2026-12-15T13:00:00Z INFO asset=AST-FRZ-01 asset_name=Continuous_Freezer_01 process_stage=Freezing state=RUNNING current_a=8.1 vibration_mm_s=2.2 throughput_upm=120 batch=B-2404\n2026-12-15T13:01:00Z INFO asset=AST-FRZ-01 asset_name=Continuous_Freezer_01 process_stage=Freezing state=RUNNING current_a=8.4 vibration_mm_s=2.6 throughput_upm=118 batch=B-2404\n2026-12-15T13:02:00Z WARN asset=AST-FRZ-01 asset_name=Continuous_Freezer_01 process_stage=Freezing state=RUNNING current_a=9.5 vibration_mm_s=3.8 throughput_upm=112 batch=B-2404\n2026-12-15T13:03:00Z WARN asset=AST-FRZ-01 asset_name=Continuous_Freezer_01 process_stage=Freezing state=RUNNING current_a=10.2 vibration_mm_s=4.4 throughput_upm=105 batch=B-2404\n2026-12-15T13:04:00Z ALARM asset=AST-FRZ-01 asset_name=Continuous_Freezer_01 process_stage=Freezing state=RUNNING current_a=11.0 vibration_mm_s=5.1 throughput_upm=96 batch=B-2404 event=EVT-778\n2026-12-15T13:04:10Z INFO incident=EVT-778 action=operator_review_required\n2026-12-15T13:05:00Z INFO asset=AST-FIL-01 asset_name=Filling_Line_01 process_stage=Packaging rate_upm=103 upstream_rate_upm=118 buffer_units=65 batch=B-2402\n2026-12-15T13:06:00Z WARN asset=AST-FIL-01 asset_name=Filling_Line_01 process_stage=Packaging rate_upm=88 upstream_rate_upm=120 buffer_units=110 batch=B-2402 event=EVT-779\n'''
(OUT/'Freezer_and_Line_Events.log').write_text(log, encoding='utf-8')

(OUT/'Quality_Deviation_Notes.txt').write_text('''QUALITY DEVIATION NOTES — SYNTHETIC DEMONSTRATION DATA\n\nIncident QD-104: Batch B-2402 was held for review after a simulated packaging-line stoppage. Quantity recorded in the CSV is 620 kg. The stoppage does not itself imply a quality defect; the batch requires traceability review and documented disposition by the authorised quality team.\n\nIncident QD-105: Batch B-2404 experienced a simulated freezer equipment warning. The log records rising motor current and vibration while throughput fell. This is a warning pattern for inspection, not a validated prediction of failure.\n\nIncident QD-106: Batch B-2401 is listed in the CSV at the hardening stage. The asset register describes AST-HRD-01 as the hardening tunnel asset.\n\nUse this pack to test answers that combine evidence from the PDF, DOCX, XLSX, CSV, LOG and TXT files. All values, records and limits are fictional.
''', encoding='utf-8')

with zipfile.ZipFile(OUT/'AQUILUME_Frozen_Foods_Sample_Pack.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in ['Operations_Handbook.pdf','Maintenance_Response_SOP.docx','Asset_Register.xlsx','Batch_Production_Records.csv','Freezer_and_Line_Events.log','Quality_Deviation_Notes.txt']:
        z.write(OUT/name, arcname=name)
print('Created sample pack:', OUT/'AQUILUME_Frozen_Foods_Sample_Pack.zip')
