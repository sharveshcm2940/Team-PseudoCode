import React from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import Navbar from './Navbar';
import Footer from './Footer';

export default function AppLayout() {
  const { pathname } = useLocation();
  return (
    <div className="min-h-screen flex flex-col text-slate-900">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:bg-white focus:text-brand-800 focus:px-4 focus:py-2 focus:rounded-lg focus:shadow-lift">
        Skip to content
      </a>
      <Navbar />
      <main id="main" key={pathname} className="page-enter flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 pb-24 md:pb-10">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}
