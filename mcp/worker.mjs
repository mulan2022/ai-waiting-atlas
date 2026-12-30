import { WebStandardStreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js";
import { createServer } from "./service.mjs";
import db from "../ai/study.json" with { type: "json" };

export default {
  async fetch(request) {
    const path=new URL(request.url).pathname;
    if(path==="/" && request.method==="GET")return new Response(db.text,{headers:{"Content-Type":"text/plain; charset=utf-8"}});
    if(path!=="/mcp"&&path!=="/mcp/")return new Response("Not found",{status:404});
    // This public, stateless server handles only JSON POSTs. No cross-site cookies or outbound requests.
    if(request.method!=="POST")return new Response("Streamable HTTP MCP. Use POST. Guide: "+db.catalog.article,{status:405,headers:{Allow:"POST"}});
    if(!request.headers.get("content-type")?.toLowerCase().startsWith("application/json"))return new Response("Expected JSON",{status:415});
    if(Number(request.headers.get("content-length"))>65536)return new Response("Too large",{status:413});
    const rd=request.body?.getReader(); let size=0;
    if(!rd)return new Response("Empty",{status:400});
    const bytes=new Uint8Array(65536);
    for(;;){
      const {done,value}=await rd.read();if(done)break;
      if(value.length>bytes.length-size){await rd.cancel();return new Response("Too large",{status:413});}
      bytes.set(value,size);size+=value.length;
    }
    let parsedBody;
    try {parsedBody=JSON.parse(new TextDecoder().decode(bytes.subarray(0,size)));}
    catch {return new Response("Invalid JSON",{status:400});}
    if (!parsedBody||Array.isArray(parsedBody)||typeof parsedBody!=="object")return new Response("One request at a time",{status:400});
    const transport=new WebStandardStreamableHTTPServerTransport({sessionIdGenerator:undefined,enableJsonResponse:true});
    const server=createServer();
    await server.connect(transport);
    try {return await transport.handleRequest(request,{parsedBody});}
    finally {await server.close();}
  }
};
