import { BrowserRouter, Route, Routes } from "react-router-dom";

import "./App.css";

import { AppLayout } from "./components/layout/AppLayout";
import { AssessmentResultPage } from "./pages/AssessmentResultPage";
import { HomePage } from "./pages/HomePage";
import { NewAssessmentPage } from "./pages/NewAssessmentPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/assessments/new" element={<NewAssessmentPage />} />
          <Route
            path="/assessments/:assessmentId"
            element={<AssessmentResultPage />}
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
