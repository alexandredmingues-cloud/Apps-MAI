import type { Metadata } from "next";
import Link from "next/link";
import { LegalPageShell } from "@/components/legal/LegalPageShell";
import { LEGAL_ENTITY, SUPPORT_EMAIL } from "@/lib/site-config";

export const metadata: Metadata = {
  title: "Politique de confidentialité & cookies",
  description:
    "Comment Monty Immobilier collecte, utilise et protège vos données personnelles, et comment exercer vos droits RGPD.",
  alternates: { canonical: "/confidentialite" },
};

export default function PrivacyPage() {
  return (
    <LegalPageShell title="Politique de confidentialité & cookies" updatedAt="2 décembre 2026">
      <section>
        <h2>Responsable du traitement</h2>
        <p>
          Le responsable du traitement est <strong>{LEGAL_ENTITY.name}</strong>, {LEGAL_ENTITY.address}.
          Pour toute question ou pour exercer vos droits, écrivez à{" "}
          <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a>.
        </p>
      </section>

      <section>
        <h2>Données collectées</h2>
        <ul>
          <li>Données d&apos;identification : nom, e-mail, téléphone, ville, nom d&apos;agence.</li>
          <li>Données de compte : identifiant, rôle, préférences et journal de connexion.</li>
          <li>Données métier : contacts CRM, critères de recherche, biens, visites et documents.</li>
          <li>Données de facturation : plan souscrit et identifiants Stripe, sans données de carte.</li>
          <li>Données techniques : adresse IP, journaux d&apos;accès et données de sécurité.</li>
        </ul>
      </section>

      <section>
        <h2>Finalités et bases légales</h2>
        <ul>
          <li>Fournir le service et gérer votre compte : exécution du contrat.</li>
          <li>Répondre à vos demandes et vous contacter : intérêt légitime ou consentement.</li>
          <li>Respecter nos obligations comptables, fiscales et de sécurité : obligation légale.</li>
          <li>Envoyer des alertes et communications : consentement, révocable à tout moment.</li>
        </ul>
      </section>

      <section>
        <h2>Destinataires et sous-traitants</h2>
        <p>
          Les données sont accessibles aux membres autorisés de votre agence et aux prestataires
          nécessaires au service (hébergement, base de données, e-mail, paiement Stripe). Ils agissent
          sur instruction et sont soumis à des obligations de confidentialité et de sécurité.
        </p>
        <p>
          Certains prestataires peuvent être situés hors de l&apos;Union européenne. Dans ce cas, les
          transferts sont encadrés par les clauses contractuelles types de la Commission européenne ou
          un mécanisme équivalent.
        </p>
      </section>

      <section>
        <h2>Durées de conservation</h2>
        <p>
          Les données de compte sont conservées pendant la durée de la relation contractuelle, puis
          archivées selon les obligations légales. Les prospects non convertis sont supprimés ou
          anonymisés après trois ans à compter du dernier contact. Les journaux de sécurité sont
          conservés pour une durée limitée et proportionnée.
        </p>
      </section>

      <section>
        <h2>Vos droits</h2>
        <p>
          Vous disposez d&apos;un droit d&apos;accès, de rectification, d&apos;effacement, de limitation,
          d&apos;opposition et de portabilité. Vous pouvez retirer votre consentement à tout moment.
          Écrivez à <a href={`mailto:${SUPPORT_EMAIL}`}>{SUPPORT_EMAIL}</a> ; une réponse vous sera
          apportée dans les délais légaux. Vous pouvez également introduire une réclamation auprès de la
          CNIL.
        </p>
      </section>

      <section>
        <h2>Cookies et stockage local</h2>
        <p>
          Le site utilise uniquement des cookies et stockages techniques nécessaires à la session, à la
          sécurité et à vos préférences (langue, session, favoris). Aucun cookie publicitaire ou de
          mesure d&apos;audience non essentiel n&apos;est déposé sans votre consentement.
        </p>
        <p>
          Vous pouvez supprimer ces données depuis les réglages de votre navigateur. La suppression du
          stockage de session peut vous déconnecter de votre espace.
        </p>
      </section>

      <section>
        <h2>Sécurité</h2>
        <p>
          Monty met en œuvre des mesures techniques et organisationnelles : chiffrement des échanges,
          isolation des données par agence, contrôle d&apos;accès par rôle, journalisation et sauvegardes.
          Aucun système n&apos;étant infaillible, nous vous invitons à utiliser un mot de passe unique et
          robuste.
        </p>
        <p>
          Voir aussi les <Link href="/cgv">conditions générales</Link> et les{" "}
          <Link href="/mentions-legales">mentions légales</Link>.
        </p>
      </section>
    </LegalPageShell>
  );
}
