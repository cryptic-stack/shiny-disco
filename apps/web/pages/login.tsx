'use client';

const LoginPage = () => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 to-slate-800 flex items-center justify-center">
      <div className="bg-slate-800 rounded-lg shadow-xl p-8 max-w-md w-full">
        <h1 className="text-3xl font-bold text-white mb-6 text-center">
          Login
        </h1>

        <p className="text-slate-300 mb-6 text-center">
          Click below to login with your Authentik account
        </p>

        <button
          onClick={() => {
            // TODO: Implement OIDC login flow
            window.location.href = '/api/v1/auth/login';
          }}
          className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 px-6 rounded-lg transition"
        >
          Login with Authentik
        </button>

        <p className="text-slate-500 text-sm mt-6 text-center">
          Redirecting to authentication provider...
        </p>
      </div>
    </div>
  );
};

export default LoginPage;
