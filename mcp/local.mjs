import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { createServer } from "./service.mjs";
await createServer().connect(new StdioServerTransport());
