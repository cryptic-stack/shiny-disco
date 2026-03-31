'use client';

const DashboardPage = () => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800 p-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-4xl font-bold text-white mb-8">Dashboard</h1>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-slate-800 rounded-lg p-6">
            <h2 className="text-sm font-semibold text-slate-400 mb-2">
              Active Labs
            </h2>
            <p className="text-3xl font-bold text-white">-</p>
          </div>

          <div className="bg-slate-800 rounded-lg p-6">
            <h2 className="text-sm font-semibold text-slate-400 mb-2">
              Total Flags
            </h2>
            <p className="text-3xl font-bold text-white">-</p>
          </div>

          <div className="bg-slate-800 rounded-lg p-6">
            <h2 className="text-sm font-semibold text-slate-400 mb-2">
              Points Earned
            </h2>
            <p className="text-3xl font-bold text-white">-</p>
          </div>
        </div>

        <div className="bg-slate-800 rounded-lg p-6">
          <h2 className="text-2xl font-bold text-white mb-4">
            Recent Activity
          </h2>
          <p className="text-slate-400">No recent activity</p>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
