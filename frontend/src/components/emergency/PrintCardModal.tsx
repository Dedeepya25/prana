import { Printer } from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import type { EmergencyProfile, EmergencyQrInfo, GuidanceConditionMeta } from '../../api/types';
import { Button, Modal } from '../ui';

export interface PrintCardModalProps {
  open: boolean;
  onClose: () => void;
  qr: EmergencyQrInfo | null;
  profile: EmergencyProfile | null;
  guidanceMeta: GuidanceConditionMeta[];
  patientLabel: string;
}

export function PrintCardModal({
  open,
  onClose,
  qr,
  profile,
  guidanceMeta,
  patientLabel,
}: PrintCardModalProps) {
  if (!qr || !qr.active || !qr.url) return null;

  const bloodGroup =
    profile?.blood_group && profile.blood_group !== 'unknown'
      ? profile.blood_group
      : 'Not set';

  const headlineLabel = profile?.headline_condition_key
    ? profile.conditions.find((c) => c.guidance_key === profile.headline_condition_key)?.label ||
      guidanceMeta.find((g) => g.key === profile.headline_condition_key)?.display_name ||
      profile.headline_condition_key
    : profile?.conditions[0]?.label || 'None listed';

  return (
    <Modal open={open} onClose={onClose} title="Wallet Emergency Card" maxWidth="max-w-4xl">
      <div className="emergency-print-root space-y-4">
        <div className="emergency-card-sheet print-only-grid">
          <article className="wallet-card wallet-card-front">
            <header className="wallet-card-brand">
              <span className="wallet-card-logo" aria-hidden="true">
                <span className="wallet-card-pulse">⌁</span>
              </span>
              <div>
                <strong>PRANA</strong>
                <span>EMERGENCY CARD</span>
              </div>
            </header>

            <div className="wallet-card-front-content">
              <div className="wallet-card-holder">
                <span>HOLDER</span>
                <strong>{patientLabel}</strong>
                <div className="wallet-card-blood">
                  <b>{bloodGroup}</b>
                  <span>BLOOD GROUP</span>
                </div>
              </div>

              <div className="wallet-card-qr">
                {qr.qr_png_base64 ? (
                  <img src={`data:image/png;base64,${qr.qr_png_base64}`} alt="Emergency QR code" />
                ) : (
                  <QRCodeSVG value={qr.url} size={126} bgColor="#FFFFFF" fgColor="#0F172A" level="M" includeMargin />
                )}
                <strong>SCAN FOR HELP</strong>
              </div>
            </div>
          </article>

          <article className="wallet-card wallet-card-back">
            <header className="wallet-card-back-brand">
              <span className="wallet-card-logo" aria-hidden="true">
                <span className="wallet-card-pulse">⌁</span>
              </span>
              <div>
                <strong>PRANA</strong>
                <span>Portable Real-time Allied Network</span>
                <span>for Authenticated Healthcare</span>
              </div>
            </header>

            <p className="wallet-card-tagline">
              <em>In the Golden Hour,</em>
              <strong>Information is Treatment.</strong>
            </p>

            <div className="wallet-card-medical">
              <b>{headlineLabel}</b>
              <span>Critical condition</span>
            </div>

            <footer className="wallet-card-back-footer">
              <span>Ambulance <strong>108</strong></span>
              <span>National Emergency <strong>112</strong></span>
            </footer>
          </article>
        </div>

        <div className="flex justify-end gap-2 pt-1 no-print">
          <Button variant="secondary" onClick={onClose}>Close</Button>
          <Button onClick={() => window.print()}><Printer className="w-4 h-4" /> Print wallet card</Button>
        </div>
      </div>
    </Modal>
  );
}
