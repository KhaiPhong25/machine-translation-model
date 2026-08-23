"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { ArrowRight, BookOpenText, CheckCircle, Eye, LockKey, ShieldCheck } from "@phosphor-icons/react";
import { useRouter } from "next/navigation";
import { ApiError, authApi } from "@/lib/api-client";

export default function AuthPage() {
  const [registering, setRegistering] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirmation, setPasswordConfirmation] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const router = useRouter();
  async function submit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      if (registering) {
        await authApi.register({ name, email, password, password_confirmation: passwordConfirmation });
      }
      await authApi.login(email, password);
      router.push("/");
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : "Unable to authenticate.");
    } finally {
      setSubmitting(false);
    }
  }
  return <main className="grid min-h-screen lg:grid-cols-[.95fr_1.05fr]">
    <section className="relative hidden overflow-hidden bg-gradient-to-br from-[#06378a] via-primary to-cyan p-12 text-white lg:flex lg:flex-col lg:justify-between">
      <div className="absolute -bottom-56 -left-48 size-[560px] rounded-full border-[100px] border-white/10" />
      <Link href="/" className="relative flex items-center gap-3 text-xl font-bold"><span className="grid size-10 place-items-center rounded-xl bg-white text-primary"><BookOpenText weight="fill" /></span>MediTranslate</Link>
      <div className="relative max-w-lg"><p className="eyebrow !text-cyan-100">Precision for professionals</p><h1 className="mt-5 text-5xl font-bold leading-tight">Medical insight should travel without friction.</h1><p className="mt-6 text-lg leading-8 text-blue-100">Secure, accurate and clinically rigorous translation for global healthcare communication.</p><div className="mt-10 flex gap-6 text-sm font-semibold text-blue-50"><span className="flex items-center gap-2"><ShieldCheck size={20} /> Secure environment</span><span className="flex items-center gap-2"><CheckCircle size={20} /> Clinical terminology</span></div></div>
      <p className="relative text-sm text-blue-100">Built for informed reading. Reviewed by humans.</p>
    </section>
    <section className="flex items-center justify-center bg-white px-5 py-12">
      <div className="w-full max-w-md fade-up">
        <Link href="/" className="mb-10 flex items-center gap-2 text-lg font-bold text-navy lg:hidden"><BookOpenText weight="fill" /> MediTranslate</Link>
        <p className="eyebrow text-primary">{registering ? "Create your account" : "Welcome back"}</p>
        <h2 className="mt-3 text-3xl font-bold">{registering ? "Start translating today" : "Sign in to your account"}</h2>
        <p className="mt-2 text-muted">{registering ? "Join the medical translation workspace." : "Enter your credentials to access your library."}</p>
        <form onSubmit={submit} className="mt-8 space-y-5">
          {registering && <label className="block"><span className="mb-2 block text-sm font-bold">Full name</span><input required value={name} onChange={(event) => setName(event.target.value)} className="focus-ring w-full rounded-lg border border-line px-4 py-3.5" placeholder="Your full name" /></label>}
          <label className="block"><span className="mb-2 block text-sm font-bold">Email address</span><input required value={email} onChange={(event) => setEmail(event.target.value)} type="email" className="focus-ring w-full rounded-lg border border-line px-4 py-3.5" placeholder="you@hospital.org" /></label>
          <label className="block"><span className="mb-2 block text-sm font-bold">Password</span><span className="relative block"><LockKey className="absolute left-4 top-3.5 text-muted" size={21} /><input required minLength={8} value={password} onChange={(event) => setPassword(event.target.value)} type={showPassword ? "text" : "password"} className="focus-ring w-full rounded-lg border border-line py-3.5 pl-12 pr-12" placeholder="At least 8 characters" /><button type="button" onClick={() => setShowPassword(!showPassword)} className="absolute right-4 top-3.5 text-muted" aria-label="Toggle password visibility"><Eye size={21} /></button></span></label>
          {registering && <label className="block"><span className="mb-2 block text-sm font-bold">Confirm password</span><input required minLength={8} value={passwordConfirmation} onChange={(event) => setPasswordConfirmation(event.target.value)} type="password" className="focus-ring w-full rounded-lg border border-line px-4 py-3.5" /></label>}
          {!registering && <div className="flex justify-between text-sm"><label className="flex items-center gap-2"><input type="checkbox" className="size-4 accent-primary" /> Remember me</label><button type="button" className="font-bold text-primary">Forgot password?</button></div>}
          {error && <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
          <button disabled={submitting} className="focus-ring flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-5 py-3.5 font-bold text-white hover:bg-navy disabled:cursor-not-allowed disabled:opacity-60">{submitting ? "Please wait…" : registering ? "Create account" : "Sign in"}<ArrowRight /></button>
        </form>
        <p className="mt-7 text-center text-sm text-muted">{registering ? "Already have an account?" : "Don’t have an account?"} <button onClick={() => setRegistering(!registering)} className="font-bold text-primary">{registering ? "Sign in" : "Register"}</button></p>
      </div>
    </section>
  </main>;
}
