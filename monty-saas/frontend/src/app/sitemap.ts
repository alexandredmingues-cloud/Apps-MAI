import type { MetadataRoute } from "next";
import { getPublicArticlesCatalog } from "@/lib/news-catalog";
import { SITE_URL } from "@/lib/site-config";

const STATIC_PATHS = [
  { path: "", priority: 1 },
  { path: "/annonces", priority: 0.9 },
  { path: "/publier", priority: 0.9 },
  { path: "/simulateurs", priority: 0.8 },
  { path: "/tarifs", priority: 0.8 },
  { path: "/actualites", priority: 0.7 },
  { path: "/coproprietes", priority: 0.6 },
  { path: "/telecharger", priority: 0.5 },
  { path: "/contact", priority: 0.5 },
  { path: "/mentions-legales", priority: 0.2 },
  { path: "/confidentialite", priority: 0.2 },
  { path: "/cgv", priority: 0.2 },
];

export default function sitemap(): MetadataRoute.Sitemap {
  const now = new Date();
  const staticEntries = STATIC_PATHS.map(({ path, priority }) => ({
    url: `${SITE_URL}${path}`,
    lastModified: now,
    changeFrequency: "weekly" as const,
    priority,
  }));

  const articles = [...getPublicArticlesCatalog("FR"), ...getPublicArticlesCatalog("PT")].map((article) => ({
    url: `${SITE_URL}/actualites/${article.slug}`,
    lastModified: new Date(article.published_at),
    changeFrequency: "monthly" as const,
    priority: 0.6,
  }));

  return [...staticEntries, ...articles];
}
