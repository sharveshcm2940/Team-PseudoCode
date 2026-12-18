import React from 'react';

export default function Footer() {
  return (
    <footer className="hidden md:block border-t border-slate-200/80 py-5 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between text-2xs text-slate-500">
        <p><strong className="font-semibold text-slate-700">Tandem</strong> · Web and Mobile Application Development · one-to-one learning support</p>
        <p>Mastery figures are estimates, not grades.</p>
      </div>
    </footer>
  );
}
