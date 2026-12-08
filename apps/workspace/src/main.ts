import { createApp } from "vue";
import { createPinia } from "pinia";
import { Dialog, Notify, Quasar } from "quasar";
import "@quasar/extras/material-icons/material-icons.css";
import "quasar/src/css/index.sass";
import "./app.css";
import App from "./App.vue";
import { router } from "./router";

createApp(App)
  .use(Quasar, { plugins: { Notify, Dialog }, config: { notify: { position: "top-right", timeout: 2500 } } })
  .use(createPinia())
  .use(router)
  .mount("#app");
