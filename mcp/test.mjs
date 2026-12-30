import { test } from "node:test";
import assert from "node:assert/strict";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { fileURLToPath } from "node:url";
import worker from "./worker.mjs";
import data from "../ai/study.json" with { type: "json" };

function run(label,transport) {
  test(label, async()=>{
    const client=new Client({name:"waiting-data-tests",version:"1"});
    try {
      await client.connect(transport);
      const tools=(await client.listTools()).tools;
      assert.equal(tools.length,9);
      assert(tools.every(t=>t.annotations.readOnlyHint));
      const call=async(name,args={})=>{
        const result=await client.callTool({name,arguments:args});
        assert(!result.isError,result.content[0].text);
        return JSON.parse(result.content[0].text);
      };
      assert.equal((await call("study_overview")).text,data.text);
      assert.equal((await call("list_chats",{experiment:"month",relationship:"多年恋人"})).active_messages,28);
      assert.equal((await call("list_chats",{experiment:"short"})).active_messages,49);
      assert.equal((await call("find_messages",{})).count,112);
      assert((await call("find_messages",{hours:168,relationship:"多年恋人"})).rows.some(x=>x.id==="S3PD"&&x.send.includes("惦记")));
      assert.equal((await call("get_chat",{id:"S3PD"})).context.history.length,16);
      const x=await call("get_curve",{word:"想念",hours:720,id:"W3PD"});
      assert.deepEqual(x.series[0].ppm,[15.47188856]);
      assert.equal((await call("get_curve",{word:"焦虑",layer:"final"})).series.length,12);
      assert.equal((await call("morning_controls")).morning_percent.J56[1].length,12);
      assert.equal((await call("search",{query:"想念"})).results[0].id,"word:想念");
      assert.equal((await call("fetch",{id:"study"})).text,data.text);
      assert.equal((await call("get_replay",{id:"S3PD",hours:168})).record.subsequent.at(-1).clock,"2026-10-23 20:12:00");
      assert((await client.callTool({name:"get_curve",arguments:{word:"想念",hours:2}})).isError);
      assert((await client.callTool({name:"fetch",arguments:{id:"../secret"}})).isError);
    }finally{await client.close();}
  });
}
run("stdio",new StdioClientTransport({command:process.execPath,args:[fileURLToPath(new URL("./local.mjs",import.meta.url))]}));
run("Worker HTTP",new StreamableHTTPClientTransport(new URL("https://example.org/mcp"),{
  fetch:async(url,init)=>worker.fetch(new Request(url,init))
}));
if(process.env.TEST_MCP_URL)run("deployed",new StreamableHTTPClientTransport(new URL(process.env.TEST_MCP_URL)));
