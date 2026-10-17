import { Navigate, Route, Routes } from "react-router-dom";

import { PlaceholderPage } from "../pages/PlaceholderPage";
import { Layout } from "./Layout";
import { NAV_ITEMS } from "./navigation";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/campaigns" replace />} />
        {NAV_ITEMS.map((item) => (
          <Route
            key={item.path}
            path={item.path}
            element={<PlaceholderPage title={item.label} />}
          />
        ))}
      </Route>
    </Routes>
  );
}
