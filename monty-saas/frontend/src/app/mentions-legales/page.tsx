import type { Metadata } from "next";
import Link from "next/link";
import { LegalPageShell } from "@/components/legal/LegalPageShell";
import { CONTACT_EMAIL, LEGAL_ENTITY } from "@/lib/site-config";

export const metadata: Metadata = {
  title: "Mentions légales",
  description: "Éditeur, hébergeur et informations légales du site Monty Immobilier.",
  alternates: { canonical: "/mentions-legales" },
};

export default function LegalNoticePage() {
  return (
    <LegalPageShell title="Mentions légales" updatedAt="2 décembre 2026">
      <section>
        <h2>Éditeur du site</h2>
        <p>
          Le site est édité par <strong>{LEGAL_ENTITY.name}</strong>, {LEGAL_ENTITY.legalForm} au capital de{" "}
          {LEGAL_ENTITY.capital}, dont le siège social est situé {LEGAL_ENTITY.address}.
        </p>
        <ul>
          <li>SIREN : {LEGAL_ENTITY.siren}</li>
          <li>RCS : {LEGAL_ENTITY.rcs}</li>
          <li>TVA intracommunautaire : {LEGAL_ENTITY.vat}</li>
          <li>Directeur de la publication : {LEGAL_ENTITY.publisher}</li>
          <li>
            Contact : <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>
          </li>
        </ul>
      </section>

      <section>
        <h2>Hébergement</h2>
        <p>
          Le site et l&apos;application sont hébergés par {LEGAL_ENTITY.hostName}, {LEGAL_ENTITY.hostAddress}.
          Les prestataires d&apos;hébergement et de paiement peuvent traiter des données techniques
          nécessaires au fonctionnement du service.
        </p>
      </section>

      <section>
        <h2>Propriété intellectuelle</h2>
        <p>
          L&apos;ensemble des contenus du site (textes, marques, logos, interfaces, bases de données,
          simulateurs et éléments graphiques) est protégé par le droit de la propriété intellectuelle.
          Toute reproduction ou exploitation non autorisée est interdite.
        </p>
      </section>

      <section>
        <h2>Responsabilité</h2>
        <p>
          Les estimations, délais de vente, simulateurs et indicateurs de prix sont fournis à titre
          indicatif et ne constituent ni une expertise immobilière certifiée, ni un conseil juridique,
          fiscal ou financier. L&apos;éditeur ne peut être tenu responsable des décisions prises sur la
          base de ces informations.
        </p>
        <p>
          Les annonces publiées par des tiers relèvent de la responsabilité de leurs auteurs. Monty
          met en œuvre des moyens de modération et de signalement, sans garantie d&apos;exhaustivité.
        </p>
      </section>

      <section>
        <h2>Liens et services tiers</h2>
        <p>
          Le site peut renvoyer vers des services tiers (Stripe, sources officielles, partenaires). Ces
          services disposent de leurs propres conditions et politiques de confidentialité.
        </p>
      </section>

      <section>
        <h2>Médiation et litiges</h2>
        <p>
          En cas de litige, le client peut adresser une réclamation à{" "}
          <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>. Les coordonnées du médiateur de la
          consommation compétent sont disponibles auprès de l&apos;éditeur. Le droit français est
          applicable, sous réserve des règles impératives protégeant les consommateurs.
        </p>
        <p>
          Voir également la <Link href="/confidentialite">politique de confidentialité</Link> et les{" "}
          <Link href="/cgv">conditions générales</Link>.
        </p>
      </section>
    </LegalPageShell>
  );
}
