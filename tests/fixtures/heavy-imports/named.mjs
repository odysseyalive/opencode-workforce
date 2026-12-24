const RUN = process.env.RUN ?? './lib/launch.mjs';
await import(RUN);
