import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import AppLayout from '../components/layout/AppLayout';
import DashboardPage from '../pages/DashboardPage';
import WorkspacePage from '../pages/WorkspacePage';
import AnalyticsPage from '../pages/AnalyticsPage';
import FacultyPage from '../pages/FacultyPage';
import LoginPage from '../pages/LoginPage';
import { RequireAuth } from '../components/auth/AuthContext';
import QuizPage from '../pages/QuizPage';
import ReportPage from '../pages/ReportPage';
import SettingsPage from '../pages/SettingsPage';
import NotFoundPage from '../pages/NotFoundPage';

export default function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<AppLayout />}>
          <Route index element={<RequireAuth><DashboardPage /></RequireAuth>} />
          <Route path="workspace/:problemId" element={<RequireAuth><WorkspacePage /></RequireAuth>} />
          <Route path="workspace" element={<RequireAuth><WorkspacePage /></RequireAuth>} />
          <Route path="faculty" element={<FacultyPage />} />
          <Route path="quiz" element={<RequireAuth><QuizPage /></RequireAuth>} />
          <Route path="report" element={<RequireAuth><ReportPage /></RequireAuth>} />
          <Route path="analytics" element={<RequireAuth><AnalyticsPage /></RequireAuth>} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

