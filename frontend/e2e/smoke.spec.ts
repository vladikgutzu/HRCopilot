import { expect,test,type Page } from "@playwright/test";
const managerPassword=process.env.DEMO_MANAGER_PASSWORD;
const employeePassword=process.env.DEMO_EMPLOYEE_PASSWORD;

async function login(page:Page,email:string,password:string|undefined){test.skip(!password,"demo password env is required");await page.goto("/");await page.getByLabel(/E-mail/i).fill(email);await page.getByLabel(/Parol/i).fill(password!);await page.getByRole("button",{name:/Intră|Sign in/i}).click();await expect(page).toHaveURL(/dashboard/);}
async function navigate(page:Page,name:RegExp){const menu=page.getByRole("button",{name:/Meniu|Menu/});if(await menu.isVisible())await menu.click();await page.getByRole("link",{name}).click();}

test("manager sees complete scoped workflows and assistant",async({page})=>{await login(page,"mihai.ionescu@example.com",managerPassword);await expect(page.getByText(/Vacanțe active/)).toBeVisible();await navigate(page,/Recrutare/);await expect(page.getByRole("heading",{name:"Recrutare"})).toBeVisible();await navigate(page,/Plecări/);await expect(page.getByRole("heading",{name:"Plecări"})).toBeVisible();await page.getByLabel("Open AI assistant").click();await expect(page.getByText("HR Assistant")).toBeVisible();await expect(page.getByText("mock",{exact:true})).toBeVisible();});

test("employee is isolated from recruitment and offboarding",async({page})=>{await login(page,"victor.munteanu@example.com",employeePassword);await expect(page.getByRole("link",{name:/Recrutare/})).toHaveCount(0);await page.goto("/recruitment");await expect(page).toHaveURL(/dashboard/);await page.goto("/offboarding");await expect(page).toHaveURL(/dashboard/);await navigate(page,/Concedii/);await expect(page.getByRole("heading",{name:/Concedii/})).toBeVisible();});
