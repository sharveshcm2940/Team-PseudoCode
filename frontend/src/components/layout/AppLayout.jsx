import React from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import Navbar from './Navbar';
import Footer from './Footer';

export default function AppLayout() {
  const { pathname } = useLocation();
  return (
    <div className="min-h-screen flex flex-col text-ink">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:bg-paper-card focus:text-ink focus:border-[1.5px] focus:border-ink focus:px-4 focus:py-2 focus:rounded-[var(--radius-card)]"
      >
        Skip to content
      </a>
      <Navbar />
      <main
        id="main"
        key={pathname}
        className="page-enter flex-1 w-full max-w-[1120px] mx-auto px-5 sm:px-8 lg:px-10 py-9 pb-24 md:pb-14"
      >
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}
