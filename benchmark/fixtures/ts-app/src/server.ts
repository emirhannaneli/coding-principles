import { createApp } from "./app.ts";
import { openDatabase } from "./db.ts";

const port = Number(process.env["PORT"] ?? 8080);
const db = openDatabase();
const app = createApp(db);

app.listen(port, () => {
  console.log(`listening on :${port}`);
});
