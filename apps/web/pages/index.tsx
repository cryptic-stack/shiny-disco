'use client';

import Link from 'next/link';

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800">
      <div className="container mx-auto px-4 py-16">
        <div className="max-w-2xl mx-auto text-center">
          <h1 className="text-5xl font-bold text-white mb-4">
            Cyber Range Portal
          </h1>
          <p className="text-xl text-slate-300 mb-8">
            Isolated cybersecurity labs with secure access and comprehensive audit trails
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-12">
            <Link
              href="/login"
              className="bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 px-6 rounded-lg transition"
            >
              Login
            </Link>

            <Link
              href="/scenarios"
              className="bg-slate-700 hover:bg-slate-600 text-white font-bold py-3 px-6 rounded-lg transition"
            >
              View Scenarios
            </Link>

            <Link
              href="/dashboard"
              className="bg-slate-700 hover:bg-slate-600 text-white font-bold py-3 px-6 rounded-lg transition"
            >
              Dashboard
            </Link>
          </div>

          <div className="mt-16 text-slate-400 text-sm">
            <p>v0.1.0</p>
          </div>
        </div>
      </div>
    </div>
  );
}
