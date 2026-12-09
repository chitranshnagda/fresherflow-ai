import type { Metadata } from "next";
import "@fontsource-variable/dm-sans/wght.css";
import "@fontsource-variable/manrope/wght.css";
import "./styles.css";

export const metadata: Metadata = {
  title: "FresherFlow AI | Find your first role",
  description: "Discover opportunities, build your skills and manage your first job search.",
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
