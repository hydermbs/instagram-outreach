import { BrowserRouter } from "react-router-dom";

import { AppRoutes } from "./router";
import { Providers } from "./providers";

export function App() {
  return (
    <Providers>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </Providers>
  );
}
