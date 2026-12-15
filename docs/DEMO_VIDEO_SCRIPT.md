# HR Copilot — two-minute demo script

The automated recording is a silent, human-paced visual tour of about 1 minute 36 seconds. It shows a highlighted cursor, deliberate clicks, typed input, all three completed cases, and Romanian on-screen captions explaining automation versus human decisions. It intentionally omits the assistant chat while the default environment uses mock AI. The narration below is optional.

## 0:00–0:15 — Dashboard

“HR Copilot centralizează recrutarea, concediile și plecările. Datele sunt limitate după rol, iar toate deciziile importante rămân la oameni.”

## 0:15–0:45 — Recruitment

“Managerul creează o vacanță. Apoi deschide «CV primite»: aceasta este o simulare clar marcată a unui CV sosit din e-mail sau CRM, fără conexiune externă reală. După alegerea vacanței, aplicația salvează PDF-ul, extrage doar fapte profesionale și creează candidatura în «Aplicat». Managerul verifică rezultatul, schimbă etapa și confirmă personal angajarea. Atunci se creează fișa angajatului și checklistul de onboarding.”

## 0:45–1:15 — Leave

“Angajatul alege perioada și explică cererea. Backendul calculează zilele lucrătoare, exclude weekendurile și sărbătorile și verifică soldul, suprapunerile și acoperirea echipei. Managerul vede toate detaliile și aprobă sau respinge; AI nu decide concediul.”

## 1:15–1:45 — Offboarding

“Managerul inițiază plecarea. Aplicația generează automat sarcini pentru predare, echipamente, documente și confirmarea accesului. Responsabilii marchează sarcinile, iar închiderea definitivă este posibilă numai după ultima zi și numai prin confirmarea administratorului.”

## 1:45–2:00 — Human control

“Automatizăm calculele, verificările, checklisturile, notificările și proiectele AI. Oamenii păstrează aprobarea concediilor, decizia de angajare și confirmarea plecării.”

Generate the recording from `frontend/` with `npm run demo:video`. The resulting WebM is written below `frontend/demo-video-output/` and must remain under two minutes.
