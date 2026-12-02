import type { Metadata } from "next";
import Link from "next/link";
import { LegalPageShell } from "@/components/legal/LegalPageShell";
import { CONTACT_EMAIL, LEGAL_ENTITY } from "@/lib/site-config";

export const metadata: Metadata = {
  title: "Conditions générales de vente et d'utilisation",
  description:
    "Conditions générales des abonnements Monty Pro, du site public et des services numériques Monty Immobilier.",
  alternates: { canonical: "/cgv" },
};

export default function TermsPage() {
  return (
    <LegalPageShell title="Conditions générales de vente et d'utilisation" updatedAt="2 décembre 2026">
      <section>
        <h2>1. Objet</h2>
        <p>
          Les présentes conditions régissent l&apos;accès au site public Monty Immobilier et aux
          abonnements Monty Pro édités par {LEGAL_ENTITY.name}. Toute souscription implique leur
          acceptation sans réserve.
        </p>
      </section>

      <section>
        <h2>2. Offres et tarifs</h2>
        <p>
          Les offres et prix sont présentés sur la page <Link href="/tarifs">Tarifs</Link>. Les prix sont
          indiqués en euros hors taxes, la TVA applicable étant ajoutée lors du paiement. Monty peut faire
          évoluer ses tarifs ; les abonnés sont informés avant toute augmentation et peuvent résilier
          avant son entrée en vigueur.
        </p>
      </section>

      <section>
        <h2>3. Souscription et paiement</h2>
        <p>
          La souscription s&apos;effectue en créant un espace agence, puis en choisissant une offre. Le
          paiement est traité par Stripe. Monty ne conserve aucune donnée de carte bancaire. L&apos;accès
          au service est activé après confirmation du paiement.
        </p>
      </section>

      <section>
        <h2>4. Durée et résiliation</h2>
        <p>
          Les abonnements sont mensuels. Ils se renouvellent automatiquement sauf résiliation depuis
          l&apos;espace d&apos;administration ou par demande à{" "}
          <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>. La résiliation prend effet à la fin de
          la période en cours. Les sommes déjà versées restent dues.
        </p>
      </section>

      <section>
        <h2>5. Accès au service</h2>
        <p>
          Monty met en œuvre les moyens raisonnables pour assurer la disponibilité et la sécurité du
          service. Des interruptions peuvent survenir pour maintenance, mise à jour ou incident. Monty ne
          garantit pas une disponibilité absolue et ne saurait être responsable des dommages indirects.
        </p>
      </section>

      <section>
        <h2>6. Obligations de l&apos;utilisateur</h2>
        <ul>
          <li>Fournir des informations exactes et maintenir la confidentialité de ses identifiants.</li>
          <li>Ne pas publier de contenu illicite, trompeur ou portant atteinte aux droits de tiers.</li>
          <li>Respecter la réglementation applicable, notamment en matière de prospection et de RGPD.</li>
          <li>Signaler sans délai toute utilisation non autorisée de son compte.</li>
        </ul>
      </section>

      <section>
        <h2>7. Contenus et responsabilité</h2>
        <p>
          Les annonces, contacts et documents sont placés sous la responsabilité de l&apos;utilisateur.
          Les estimations, simulateurs et indicateurs sont indicatifs et ne constituent pas une expertise
          certifiée. Monty peut retirer tout contenu manifestement illicite ou contraire aux présentes
          conditions.
        </p>
      </section>

      <section>
        <h2>8. Propriété intellectuelle</h2>
        <p>
          Monty conserve l&apos;ensemble des droits sur le service, ses logiciels, marques et contenus.
          L&apos;utilisateur bénéficie d&apos;un droit d&apos;usage non exclusif, non transférable et
          limité à la durée de son abonnement. Les données métier de l&apos;utilisateur restent sa
          propriété.
        </p>
      </section>

      <section>
        <h2>9. Données personnelles</h2>
        <p>
          Le traitement des données est décrit dans la{" "}
          <Link href="/confidentialite">politique de confidentialité</Link>. L&apos;utilisateur garantit
          disposer d&apos;une base légale pour les contacts et prospects enregistrés dans le service.
        </p>
      </section>

      <section>
        <h2>10. Droit applicable et litiges</h2>
        <p>
          Les présentes conditions sont soumises au droit français. En cas de litige, les parties
          rechercheront une solution amiable avant toute action. Le consommateur peut recourir
          gratuitement au médiateur de la consommation compétent. Les tribunaux compétents seront ceux du
          ressort du siège de l&apos;éditeur, sous réserve des règles impératives applicables aux
          consommateurs.
        </p>
      </section>

      <section>
        <h2>11. Contact</h2>
        <p>
          Pour toute question relative aux présentes conditions :{" "}
          <a href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>. Voir également les{" "}
          <Link href="/mentions-legales">mentions légales</Link>.
        </p>
      </section>
    </LegalPageShell>
  );
}
