"use client";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { SearchBar } from "@/components/SearchBar";
import { Results } from "@/components/Results";

function SearchInner() {
  const params = useSearchParams();
  return (
    <>
      <SearchBar initial={Object.fromEntries(params.entries())} />
      <Results key={params.toString()} params={new URLSearchParams(params.toString())} />
    </>
  );
}

export default function SearchPage() {
  return <div className="mx-auto max-w-7xl px-5 py-8"><h1 className="mb-6 text-4xl">Explore stays</h1><Suspense><SearchInner /></Suspense></div>;
}
