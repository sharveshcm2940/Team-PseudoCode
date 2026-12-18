import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import AppLayout from '../components/layout/AppLayout';
import DashboardPage from '../pages/DashboardPage';
import WorkspacePage from '../pages/WorkspacePage';
import AnalyticsPage from '../pages/AnalyticsPage';
import FacultyPage from '../pages/FacultyPage';
import QuizPage from '../pages/QuizPage';
import ReportPage from '../pages/ReportPage';
import SettingsPage from '../pages/SettingsPage';
import NotFoundPage from '../pages/NotFoundPage';

export default function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="workspace/:problemId" element={<WorkspacePage />} />
          <Route path="workspace" element={<WorkspacePage />} />
          <Route path="faculty" element={<FacultyPage />} />
          <Route path="quiz" element={<QuizPage />} />
          <Route path="report" element={<ReportPage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

