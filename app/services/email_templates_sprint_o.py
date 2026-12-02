"""Email templates for Sprint O Phase 3 — 8 branded templates."""

# Template 1: Welcome Email
WELCOME_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#4CAF50,#45a049);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
          <p style="margin:4px 0 0;color:rgba(255,255,255,0.85);font-size:14px;">SMS Verification Platform</p>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;">
          <h2 style="margin:0 0 16px;color:#111827;font-size:22px;font-weight:700;">Welcome to Vrenum! 🎉</h2>
          <p style="margin:0 0 24px;color:#6b7280;font-size:15px;line-height:1.6;">
            You're all set. Vrenum gives you instant phone numbers for SMS verification across 1,800+ services in 200+ countries.
          </p>
          <table cellpadding="0" cellspacing="0" style="margin-bottom:24px;">
            <tr>
              <td style="background:linear-gradient(135deg,#4CAF50,#45a049);border-radius:8px;">
                <a href="https://vrenum.app/verify" style="display:inline-block;padding:14px 32px;color:#ffffff;font-size:16px;font-weight:700;text-decoration:none;">Start Verifying →</a>
              </td>
            </tr>
          </table>
          <p style="margin:24px 0 0;color:#9ca3af;font-size:12px;">
            © 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a>
          </p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Template 2: Verification Code Email
VERIFICATION_CODE_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#2196F3,#1976D2);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
          <p style="margin:4px 0 0;color:rgba(255,255,255,0.85);font-size:14px;">Your verification code</p>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;text-align:center;">
          <h2 style="margin:0 0 8px;color:#111827;font-size:22px;font-weight:700;">Your SMS code is ready</h2>
          <p style="margin:0 0 32px;color:#6b7280;font-size:15px;">Use this code to complete your verification.</p>
          <div style="background:#f9fafb;border:2px dashed #e5e7eb;border-radius:12px;padding:24px;margin-bottom:24px;">
            <span style="font-size:40px;font-weight:800;letter-spacing:12px;color:#111827;font-family:monospace;">{{CODE}}</span>
          </div>
          <p style="margin:0;color:#9ca3af;font-size:13px;">Expires in <strong>10 minutes</strong>.</p>
        </td>
      </tr>
      <tr>
        <td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #e5e7eb;text-align:center;">
          <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a></p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Template 3: Payment Success Email
PAYMENT_SUCCESS_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#4CAF50,#45a049);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
          <p style="margin:4px 0 0;color:rgba(255,255,255,0.85);font-size:14px;">Payment Receipt</p>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;">
          <h2 style="margin:0 0 8px;color:#111827;font-size:22px;font-weight:700;">✅ Payment Successful</h2>
          <p style="margin:0 0 24px;color:#6b7280;font-size:15px;">Your account has been credited successfully.</p>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f9fafb;border-radius:12px;overflow:hidden;margin-bottom:24px;">
            <tr style="border-bottom:1px solid #e5e7eb;">
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Amount Paid</td>
              <td style="padding:14px 20px;color:#111827;font-size:14px;font-weight:600;text-align:right;">{{AMOUNT}}</td>
            </tr>
            <tr style="border-bottom:1px solid #e5e7eb;">
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Credits Added</td>
              <td style="padding:14px 20px;color:#4CAF50;font-size:14px;font-weight:700;text-align:right;">+{{CREDITS}}</td>
            </tr>
            <tr>
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">New Balance</td>
              <td style="padding:14px 20px;color:#2196F3;font-size:16px;font-weight:800;text-align:right;">{{BALANCE}}</td>
            </tr>
          </table>
          <table cellpadding="0" cellspacing="0">
            <tr>
              <td style="background:linear-gradient(135deg,#4CAF50,#45a049);border-radius:8px;">
                <a href="https://vrenum.app/verify" style="display:inline-block;padding:12px 28px;color:#ffffff;font-size:15px;font-weight:700;text-decoration:none;">Start Verifying →</a>
              </td>
            </tr>
          </table>
        </td>
      </tr>
      <tr>
        <td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #e5e7eb;text-align:center;">
          <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a></p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Template 4: Low Balance Alert
LOW_BALANCE_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#FF9800,#F57C00);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
          <p style="margin:4px 0 0;color:rgba(255,255,255,0.85);font-size:14px;">Low Balance Alert</p>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;">
          <h2 style="margin:0 0 8px;color:#111827;font-size:22px;font-weight:700;">⚠️ Low Balance Alert</h2>
          <p style="margin:0 0 24px;color:#6b7280;font-size:15px;">Your Vrenum account balance is running low. Top up now to keep verifying without interruption.</p>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#fffbeb;border-radius:12px;overflow:hidden;margin-bottom:24px;">
            <tr>
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Current Balance</td>
              <td style="padding:14px 20px;color:#FF9800;font-size:16px;font-weight:800;text-align:right;">{{BALANCE}}</td>
            </tr>
          </table>
          <table cellpadding="0" cellspacing="0">
            <tr>
              <td style="background:linear-gradient(135deg,#FF9800,#F57C00);border-radius:8px;">
                <a href="https://vrenum.app/wallet" style="display:inline-block;padding:12px 28px;color:#ffffff;font-size:15px;font-weight:700;text-decoration:none;">Add Credits →</a>
              </td>
            </tr>
          </table>
        </td>
      </tr>
      <tr>
        <td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #e5e7eb;text-align:center;">
          <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a></p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Template 5: Tier Upgrade Email
TIER_UPGRADE_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#9C27B0,#7B1FA2);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
          <p style="margin:4px 0 0;color:rgba(255,255,255,0.85);font-size:14px;">Plan Upgrade</p>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;">
          <h2 style="margin:0 0 16px;color:#111827;font-size:22px;font-weight:700;">You've upgraded to {{TIER}}! ⭐</h2>
          <p style="margin:0 0 24px;color:#6b7280;font-size:15px;line-height:1.6;">
            Your plan has been upgraded. Here's what you've unlocked:
          </p>
          <div style="background:#f0fdf4;border-radius:12px;padding:20px;margin-bottom:24px;">
            <table width="100%" cellpadding="0" cellspacing="0">
              {{FEATURES}}
            </table>
          </div>
          <table cellpadding="0" cellspacing="0">
            <tr>
              <td style="background:linear-gradient(135deg,#9C27B0,#7B1FA2);border-radius:8px;">
                <a href="https://vrenum.app/dashboard" style="display:inline-block;padding:14px 32px;color:#ffffff;font-size:16px;font-weight:700;text-decoration:none;">Go to Dashboard →</a>
              </td>
            </tr>
          </table>
        </td>
      </tr>
      <tr>
        <td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #e5e7eb;text-align:center;">
          <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a></p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Template 6: Refund Notification
REFUND_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#4CAF50,#45a049);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;">
          <h2 style="margin:0 0 8px;color:#111827;font-size:22px;font-weight:700;">🔄 Refund Processed</h2>
          <p style="margin:0 0 24px;color:#6b7280;font-size:15px;">Your refund has been successfully processed and credited to your wallet.</p>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f0fdf4;border-radius:12px;overflow:hidden;margin-bottom:24px;">
            <tr style="border-bottom:1px solid #bbf7d0;">
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Refund Amount</td>
              <td style="padding:14px 20px;color:#4CAF50;font-size:16px;font-weight:800;text-align:right;">+{{AMOUNT}}</td>
            </tr>
            <tr>
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">New Balance</td>
              <td style="padding:14px 20px;color:#2196F3;font-size:16px;font-weight:800;text-align:right;">{{BALANCE}}</td>
            </tr>
          </table>
          <table cellpadding="0" cellspacing="0">
            <tr>
              <td style="background:linear-gradient(135deg,#4CAF50,#45a049);border-radius:8px;">
                <a href="https://vrenum.app/verify" style="display:inline-block;padding:12px 28px;color:#ffffff;font-size:15px;font-weight:700;text-decoration:none;">Start New Verification →</a>
              </td>
            </tr>
          </table>
        </td>
      </tr>
      <tr>
        <td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #e5e7eb;text-align:center;">
          <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a></p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Template 7: Admin Alert
ADMIN_ALERT_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#F44336,#D32F2F);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
          <p style="margin:4px 0 0;color:rgba(255,255,255,0.85);font-size:14px;">Admin Alert</p>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;">
          <h2 style="margin:0 0 8px;color:#111827;font-size:22px;font-weight:700;">⚠️ {{ALERT_TYPE}}</h2>
          <p style="margin:0 0 24px;color:#6b7280;font-size:15px;">{{ALERT_MESSAGE}}</p>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#fef2f2;border-radius:12px;overflow:hidden;margin-bottom:24px;">
            <tr>
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Timestamp</td>
              <td style="padding:14px 20px;color:#111827;font-size:14px;text-align:right;">{{TIMESTAMP}}</td>
            </tr>
          </table>
          <table cellpadding="0" cellspacing="0">
            <tr>
              <td style="background:linear-gradient(135deg,#F44336,#D32F2F);border-radius:8px;">
                <a href="https://vrenum.app/admin" style="display:inline-block;padding:12px 28px;color:#ffffff;font-size:15px;font-weight:700;text-decoration:none;">View Admin Panel →</a>
              </td>
            </tr>
          </table>
        </td>
      </tr>
      <tr>
        <td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #e5e7eb;text-align:center;">
          <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a></p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Template 8: Crypto Deposit Confirmation
CRYPTO_DEPOSIT_EMAIL_TEMPLATE = """
<html>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:'Helvetica Neue',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:40px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
      <tr>
        <td style="background:linear-gradient(135deg,#FF9800,#F57C00);padding:32px 40px;text-align:center;">
          <h1 style="margin:0;color:#ffffff;font-size:28px;font-weight:800;">Vrenum</h1>
          <p style="margin:4px 0 0;color:rgba(255,255,255,0.85);font-size:14px;">Crypto Deposit Received</p>
        </td>
      </tr>
      <tr>
        <td style="padding:40px;">
          <h2 style="margin:0 0 8px;color:#111827;font-size:22px;font-weight:700;">💰 Deposit Received</h2>
          <p style="margin:0 0 24px;color:#6b7280;font-size:15px;">Your crypto deposit has been received and is pending admin approval.</p>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f9fafb;border-radius:12px;overflow:hidden;margin-bottom:24px;">
            <tr style="border-bottom:1px solid #e5e7eb;">
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Asset</td>
              <td style="padding:14px 20px;color:#111827;font-size:14px;font-weight:600;text-align:right;">{{ASSET}}</td>
            </tr>
            <tr style="border-bottom:1px solid #e5e7eb;">
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Amount</td>
              <td style="padding:14px 20px;color:#111827;font-size:14px;font-weight:600;text-align:right;">{{AMOUNT}}</td>
            </tr>
            <tr>
              <td style="padding:14px 20px;color:#6b7280;font-size:14px;">Status</td>
              <td style="padding:14px 20px;color:#FF9800;font-size:14px;font-weight:600;text-align:right;">Pending Approval</td>
            </tr>
          </table>
          <p style="margin:0;color:#9ca3af;font-size:13px;">You'll receive a confirmation email once your deposit is approved.</p>
        </td>
      </tr>
      <tr>
        <td style="background:#f9fafb;padding:24px 40px;border-top:1px solid #e5e7eb;text-align:center;">
          <p style="margin:0;color:#9ca3af;font-size:12px;">© 2026 Vrenum · <a href="https://vrenum.app" style="color:#9ca3af;">vrenum.app</a></p>
        </td>
      </tr>
    </table>
  </td></tr>
</table>
</body></html>
"""

# Export all templates
EMAIL_TEMPLATES = {
    "welcome": WELCOME_EMAIL_TEMPLATE,
    "verification_code": VERIFICATION_CODE_EMAIL_TEMPLATE,
    "payment_success": PAYMENT_SUCCESS_EMAIL_TEMPLATE,
    "low_balance": LOW_BALANCE_EMAIL_TEMPLATE,
    "tier_upgrade": TIER_UPGRADE_EMAIL_TEMPLATE,
    "refund": REFUND_EMAIL_TEMPLATE,
    "admin_alert": ADMIN_ALERT_EMAIL_TEMPLATE,
    "crypto_deposit": CRYPTO_DEPOSIT_EMAIL_TEMPLATE,
}
