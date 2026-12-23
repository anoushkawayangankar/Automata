const {chromium}=require(process.env.PLAYWRIGHT_MODULE || "playwright");
const {mkdirSync}=require("node:fs");
const {randomUUID}=require("node:crypto");
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({channel:"chrome",headless:true});
 try {
 const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});
 const errors=[], failures=[], responses=[];
 page.on("pageerror",e=>errors.push(String(e)));
 page.on("console",msg=>{if(msg.type()==="error" && !msg.text().includes("503")) errors.push({text:msg.text(),url:msg.location().url});});
 page.on("requestfailed",r=>{if(!r.failure().errorText.includes("ABORTED")) failures.push(r.failure().errorText);});
 page.on("response",r=>{if(r.status()>=400 && !r.url().endsWith("/readiness"))responses.push([r.status(),new URL(r.url()).pathname]);});
 const key=process.env.SIMULATION_API_KEY;
 assert.ok(key, "Set SIMULATION_API_KEY for the disposable test instance");
 const connectorName = "Playwright audit " + randomUUID().slice(0,8);
 mkdirSync("docs/verification/screenshots",{recursive:true});
 await page.goto(process.env.AUDIT_FRONTEND_URL || "http://localhost:13000");
 await page.getByRole("button",{name:"Integrations",exact:true}).click();
 await page.getByLabel("Development API key").fill(key);
 await page.getByLabel("Name",{exact:true}).fill(connectorName);
 await page.getByLabel("Field mapping").fill(JSON.stringify({activity:"step"}));
 await page.getByRole("button",{name:"Create connector"}).click();
 const connector=page.getByLabel("Existing connector");
 await page.waitForFunction(()=>document.querySelector("select:has(option[value=''])")?.value);
 const source=await connector.inputValue();
 await page.getByRole("button",{name:"Test connection"}).click();
 await page.getByText(connectorName + " · json · healthy").waitFor({state:"attached"});
 const events=["ABC","ADC","ABC","ABBC"].flatMap((sequence,i)=>Array.from(sequence,(step,j)=>({
 external_event_id:i+"-"+j,case_id:"case-"+i,step,entity_type:"order",entity_id:"order-"+i,status:"completed",
 timestamp:new Date(Date.UTC(2025,0,i+1,0,j)).toISOString()
 })));
 await page.getByLabel("CSV / JSON upload").setInputFiles({name:"audit.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify([...events,{step:"Invalid fixture"}]))});
 await page.getByRole("button",{name:"Upload and ingest"}).click();
 await page.getByText(/Accepted 13 · Rejected 1 · Duplicates 0/).last().waitFor();
 await page.getByText(/Invalid fixture/).last().waitFor();
 await page.screenshot({path:"docs/verification/screenshots/ingestion.png",fullPage:true});
 await page.getByRole("button",{name:"Process Intelligence",exact:true}).click();
 await page.getByLabel("Development key").fill(key);
 await page.getByLabel("Connector ID").fill(source);
 await page.getByRole("button",{name:"Start analysis"}).click();
 await page.getByText(/completed · 100%/).waitFor();
 await page.locator(".react-flow__node").first().waitFor();
 await page.locator(".react-flow__node").first().click();
 await page.getByRole("heading",{name:/Node, transition or case inspection/}).waitFor();
 await page.screenshot({path:"docs/verification/screenshots/process-graph.png",fullPage:true});
 await page.getByRole("button",{name:"variants",exact:true}).click();
 await page.getByRole("button",{name:/Inspect v/}).first().click();
 const first=(await page.getByRole("button",{name:/Inspect v/}).first().textContent()).match(/v\d+/)[0];
 await page.getByLabel("Reference variant ID").fill(first);
 await page.getByRole("button",{name:/Compare with v/}).last().click();
 await page.getByText(/mean_duration_delta_seconds/).waitFor();
 for(const [name, evidence] of [["bottlenecks","share_of_case_elapsed"],["conformance","log_fitness"],["patterns","support"],["opportunities","hypothetical_savings_seconds"]]){
  await page.getByRole("button",{name,exact:true}).click();
  await page.locator("pre").filter({hasText:evidence}).first().waitFor();
 }
 for(const name of ["Export PNML model","Export analysis report"]){
  const [download]=await Promise.all([page.waitForEvent("download"),page.getByRole("button",{name}).click()]);
  assert.match(download.suggestedFilename(),/\.(pnml|json)$/);
 }
 console.log(JSON.stringify({events:events.length,errors,failures,responses}));
 assert.deepEqual(errors.filter(e=>!e.url.endsWith("/favicon.ico")),[]); assert.deepEqual(failures,[]); assert.deepEqual(responses,[]);
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
