import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./hooks/useAuth";
import { MainLayout } from "./layouts/MainLayout";
import { OverviewPage } from "./pages/OverviewPage";
import { InvestigationsPage } from "./pages/InvestigationsPage";
import { InvestigationDetailPage } from "./pages/InvestigationDetailPage";
import { FairnessLabPage } from "./pages/FairnessLabPage";
import { DataHealthPage } from "./pages/DataHealthPage";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<MainLayout />}>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/investigations" element={<InvestigationsPage />} />
            <Route path="/investigations/:findingId" element={<InvestigationDetailPage />} />
            <Route path="/fairness-lab" element={<FairnessLabPage />} />
            <Route path="/data-health" element={<DataHealthPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
