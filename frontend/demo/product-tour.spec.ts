import { expect, test, type Locator, type Page } from "@playwright/test";

const managerPassword = process.env.DEMO_MANAGER_PASSWORD;
const employeePassword = process.env.DEMO_EMPLOYEE_PASSWORD;

async function pause(page: Page, milliseconds = 1400) { await page.waitForTimeout(milliseconds); }
async function humanType(locator: Locator, value: string, secret = false) { await locator.click(); await locator.press("Control+A"); if (secret) await locator.fill(value); else await locator.pressSequentially(value, { delay: 42 }); }
async function login(page: Page, email: string, password: string) { await page.goto("/"); await humanType(page.getByLabel(/E-mail/i), email); await humanType(page.getByLabel(/Parol/i), password, true); await pause(page, 500); await page.getByRole("button", { name: /Intră|Sign in/i }).click(); await expect(page).toHaveURL(/dashboard/); await pause(page, 2200); }
async function logout(page: Page) { await page.getByRole("button", { name: /Ieșire|Sign out/i }).click(); await expect(page).toHaveURL(/\/$/); await expect(page.getByLabel(/E-mail/i)).toBeVisible(); }
async function caption(page: Page, title: string, text: string, milliseconds = 1900) { await page.evaluate(({title,text}) => { document.getElementById("demo-caption")?.remove(); const box=document.createElement("div"); box.id="demo-caption"; box.innerHTML=`<strong>${title}</strong><span>${text}</span>`; box.style.cssText="position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:2147483646;width:min(820px,calc(100vw - 48px));padding:16px 20px;border-radius:16px;background:rgba(15,23,42,.94);color:white;box-shadow:0 18px 50px rgba(15,23,42,.35);font:15px/1.45 Inter,system-ui;display:flex;gap:14px;align-items:center"; const strong=box.querySelector("strong")! as HTMLElement; strong.style.cssText="white-space:nowrap;color:#fda4af;font-size:16px"; const span=box.querySelector("span")! as HTMLElement; span.style.cssText="color:#e2e8f0"; document.body.appendChild(box); },{title,text}); await page.waitForTimeout(milliseconds); await page.evaluate(()=>document.getElementById("demo-caption")?.remove()); }

test("three complete HR Copilot cases", async ({ page }) => {
  test.skip(!managerPassword || !employeePassword, "Both demo passwords are required");
  const marker = Date.now().toString().slice(-6);
  const vacancyTitle = `QA Engineer Demo ${marker}`;
  let candidateName = "";
  const leaveStartDate = new Date(Date.UTC(2027, 3, 1 + (Number(marker) % 180)));
  while ([0, 6].includes(leaveStartDate.getUTCDay())) leaveStartDate.setUTCDate(leaveStartDate.getUTCDate() + 1);
  const leaveEndDate = new Date(leaveStartDate); leaveEndDate.setUTCDate(leaveEndDate.getUTCDate() + 2);
  const leaveStart = leaveStartDate.toISOString().slice(0, 10);
  const leaveEnd = leaveEndDate.toISOString().slice(0, 10);

  await page.addInitScript(() => {
    window.addEventListener("DOMContentLoaded", () => {
      const pointer = document.createElement("div");
      pointer.id = "demo-pointer";
      pointer.style.cssText = "position:fixed;width:18px;height:18px;border:3px solid #ef4444;border-radius:50%;z-index:2147483647;pointer-events:none;transform:translate(-50%,-50%);box-shadow:0 0 0 3px rgba(255,255,255,.85);transition:width .12s,height .12s,background .12s";
      document.documentElement.appendChild(pointer);
      document.addEventListener("mousemove", (event) => { pointer.style.left = `${event.clientX}px`; pointer.style.top = `${event.clientY}px`; });
      document.addEventListener("mousedown", () => { pointer.style.width = "30px"; pointer.style.height = "30px"; pointer.style.background = "rgba(239,68,68,.25)"; });
      document.addEventListener("mouseup", () => { pointer.style.width = "18px"; pointer.style.height = "18px"; pointer.style.background = "transparent"; });
    });
  });

  await login(page, "mihai.ionescu@example.com", managerPassword!);
  await caption(page,"HR Copilot","Trei procese într-un singur spațiu: angajare, concedii și plecări. Deciziile rămân la oameni.",2400);
  await caption(page,"1 · Angajare","Managerul creează postul, importă un CV simulat și confirmă personal angajarea.");
  await page.getByRole("link", { name: /Recrutare/ }).click();
  await page.locator("form select").first().selectOption({ index: 1 });
  await humanType(page.getByPlaceholder("Titlu"), vacancyTitle);
  await humanType(page.getByPlaceholder(/Responsabilități/), "Testare aplicație\nDocumentarea rezultatelor");
  await humanType(page.getByPlaceholder(/Competențe obligatorii/), "QA, Playwright");
  await humanType(page.getByPlaceholder("Descriere"), "Rol demonstrativ pentru fluxul de recrutare.");
  await page.getByRole("button", { name: "Creează draft" }).click();
  const vacancyCard = page.locator("article", { hasText: vacancyTitle });
  await expect(vacancyCard).toBeVisible(); await pause(page); await vacancyCard.getByRole("button", { name: "Deschide" }).click(); await pause(page);
  await caption(page,"Publicare internă","Vacanța este deschisă în HR Copilot. Publicarea externă ar folosi API-ul job board-ului.",2000);
  await page.getByRole("button", { name: "Pregătește e-mail" }).click();
  await expect(page.getByLabel("Editable AI draft")).toBeVisible();
  await caption(page,"Comunicare asistată","AI pregătește un e-mail editabil. Managerul îl verifică și îl copiază; aplicația nu îl trimite automat.",2200);

  await page.getByRole("button", { name: "CV primite" }).click();
  await caption(page,"CV din e-mail / CRM","Conector demonstrativ: simulează un PDF primit. Nu există o conexiune externă reală.",2400);
  const rabotaCard = page.locator("article", { hasText: "Rabota.md" });
  const incomingVacancy = rabotaCard.getByLabel("Vacanță pentru CV");
  const incomingVacancyValue = await incomingVacancy.locator("option", { hasText: vacancyTitle }).getAttribute("value");
  await incomingVacancy.selectOption(incomingVacancyValue!);
  const importResponse = page.waitForResponse((response) => response.url().includes("/demo/incoming-applications/") && response.request().method() === "POST" && response.ok());
  await rabotaCard.getByRole("button", { name: "Importă CV și creează aplicația" }).click();
  const imported = await (await importResponse).json();
  candidateName = imported.candidate.name;
  await expect(page.getByText("Experiență identificată")).toBeVisible();
  await caption(page,"Parsare CV","Sistemul extrage experiența, competențele, educația și dovezile, apoi le compară factual cu cerințele.",2600);
  await page.getByRole("button", { name: "Deschide în Pipeline" }).click();
  await caption(page,"Control uman","Aplicația ajunge în «Aplicat». AI nu oferă scor, nu clasifică și nu decide.",2200);
  const applicationCard = page.locator("article", { hasText: candidateName });
  await expect(applicationCard).toBeVisible({ timeout: 15_000 }); await pause(page);
  await applicationCard.getByRole("button", { name: /Următorul: Evaluare/ }).click(); await pause(page);
  await applicationCard.getByRole("button", { name: /Următorul: Interviu/ }).click(); await pause(page);
  await applicationCard.getByRole("button", { name: /Următorul: Ofertă/ }).click(); await pause(page);
  await applicationCard.getByRole("button", { name: "Confirmă angajarea" }).click();
  await humanType(page.getByLabel("Funcția"), "QA Engineer");
  await page.getByLabel("Data începerii").fill("2027-01-15");
  await page.getByRole("button", { name: "Creează angajatul" }).click();
  await expect(applicationCard.getByText(/Angajat creat/)).toBeVisible(); await pause(page, 1800);
  await caption(page,"Confirmare umană","Managerul confirmă angajarea; sistemul creează angajatul și sarcinile de onboarding.",2200);

  await logout(page); await login(page, "victor.munteanu@example.com", employeePassword!);
  await caption(page,"2 · Concediu","Angajatul alege perioada și trimite cererea. Sistemul calculează; managerul decide.");
  await page.getByRole("link", { name: /Concedii/ }).click();
  await page.locator("form select").selectOption({ index: 2 });
  await page.getByLabel("Data de început").fill(leaveStart);
  await page.getByLabel("Data de sfârșit").fill(leaveEnd);
  await humanType(page.getByLabel("Explicație"), `Cerere demonstrativă ${marker}`);
  await page.getByRole("button", { name: "Verifică perioada" }).click();
  await expect(page.getByText(/Zile lucrătoare/)).toBeVisible(); await pause(page, 1400);
  await caption(page,"Calcul automat","Sunt verificate zilele lucrătoare, soldul, suprapunerile și acoperirea echipei.",2200);
  await page.getByRole("button", { name: "Trimite cererea" }).click();
  await expect(page.getByText(`Cerere demonstrativă ${marker}`)).toBeVisible(); await pause(page, 1400);
  await logout(page); await login(page, "mihai.ionescu@example.com", managerPassword!);
  await page.getByRole("link", { name: /Concedii/ }).click();
  const leaveCard = page.locator("article", { hasText: `Cerere demonstrativă ${marker}` });
  await expect(leaveCard).toBeVisible(); await pause(page, 1200);
  await leaveCard.getByRole("button", { name: "Aprobă" }).click();
  await expect(leaveCard.getByText("Aprobat", { exact: true })).toBeVisible(); await pause(page, 1600);
  await caption(page,"Decizie umană","Managerul vede toate detaliile și aprobă. Sistemul actualizează soldul, auditul și notificarea.",2200);

  await page.getByRole("link", { name: /Plecări/ }).click();
  await caption(page,"3 · Plecarea angajatului","Managerul indică ultima zi; checklistul și termenele sunt generate automat.");
  await page.locator("form select").selectOption({ label: `${candidateName} — QA Engineer` });
  await page.getByLabel("Ultima zi de lucru").fill("2027-03-31");
  await page.getByRole("button", { name: "Confirmă inițierea" }).click();
  const offboardingCard = page.locator("article", { hasText: candidateName });
  await expect(offboardingCard).toBeVisible();
  await expect(offboardingCard.locator("select")).toHaveCount(6);
  await pause(page, 3500);
  await caption(page,"Automatizat vs. uman","Sistemul urmărește 6 sarcini. Responsabilii confirmă executarea, iar administratorul închide procesul.",2600);
  await caption(page,"Rezultat","Mai puțină muncă administrativă, fără automatizarea deciziilor de angajare, concediu sau plecare.",2600);
});
