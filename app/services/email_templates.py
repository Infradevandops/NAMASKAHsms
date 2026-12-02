"""Branded email templates for Vrenum SMS platform."""

EMAIL_TEMPLATES = {
    "welcome": {
        "subject": "Welcome to Vrenum SMS - Get Started Today",
        "html": """
        <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); color: white; padding: 40px; text-align: center;">
                    <h1 style="margin: 0; font-size: 28px;">Welcome to Vrenum SMS</h1>
                    <p style="margin: 10px 0 0 0; opacity: 0.9;">Your SMS verification platform is ready</p>
                </div>
                <div style="padding: 40px;">
                    <p>Hi {{user_name}},</p>
                    <p>Thank you for joining Vrenum SMS! We're excited to have you on board.</p>
                    <h2 style="color: #4CAF50; font-size: 18px;">Get Started in 3 Steps:</h2>
                    <ol style="color: #666; line-height: 1.8;">
                        <li>Choose your plan (Freemium, Pro, or Custom)</li>
                        <li>Add credits to your wallet</li>
                        <li>Start verifying SMS instantly</li>
                    </ol>
                    <div style="background: #f0f8f5; border-left: 4px solid #4CAF50; padding: 15px; margin: 20px 0; border-radius: 4px;">
                        <p style="margin: 0; color: #4CAF50; font-weight: bold;">💡 Pro Tip:</p>
                        <p style="margin: 5px 0 0 0; color: #666;">Upgrade to Pro for just $25/month and get $15 in monthly quota!</p>
                    </div>
                    <a href="{{dashboard_url}}" style="display: inline-block; background: #4CAF50; color: white; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-weight: bold; margin: 20px 0;">Go to Dashboard</a>
                    <p style="color: #999; font-size: 12px; margin-top: 30px;">Questions? Contact us at support@vrenum.app</p>
                </div>
            </div>
        </body>
        </html>
        """,
    },
    "payment_success": {
        "subject": "Payment Received - Credits Added to Your Account",
        "html": """
        <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); color: white; padding: 40px; text-align: center;">
                    <h1 style="margin: 0; font-size: 28px;">✓ Payment Received</h1>
                </div>
                <div style="padding: 40px;">
                    <p>Hi {{user_name}},</p>
                    <p>Your payment has been successfully processed!</p>
                    <div style="background: #f0f8f5; border: 1px solid #4CAF50; border-radius: 8px; padding: 20px; margin: 20px 0;">
                        <p style="margin: 0; color: #666;"><strong>Amount:</strong> {{amount}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Credits Added:</strong> {{credits}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>New Balance:</strong> {{new_balance}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Transaction ID:</strong> {{transaction_id}}</p>
                    </div>
                    <a href="{{dashboard_url}}" style="display: inline-block; background: #4CAF50; color: white; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-weight: bold; margin: 20px 0;">View Dashboard</a>
                    <p style="color: #999; font-size: 12px; margin-top: 30px;">Need help? Contact billing@vrenum.app</p>
                </div>
            </div>
        </body>
        </html>
        """,
    },
    "verification_complete": {
        "subject": "SMS Verification Complete - Your Code",
        "html": """
        <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); color: white; padding: 40px; text-align: center;">
                    <h1 style="margin: 0; font-size: 28px;">✓ Verification Ready</h1>
                </div>
                <div style="padding: 40px;">
                    <p>Hi {{user_name}},</p>
                    <p>Your SMS verification is ready! Here are the details:</p>
                    <div style="background: #f0f8f5; border: 1px solid #4CAF50; border-radius: 8px; padding: 20px; margin: 20px 0;">
                        <p style="margin: 0; color: #666;"><strong>Service:</strong> {{service}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Phone Number:</strong> {{phone_number}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Country:</strong> {{country}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Expires In:</strong> {{expiry_time}}</p>
                    </div>
                    <a href="{{verification_url}}" style="display: inline-block; background: #4CAF50; color: white; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-weight: bold; margin: 20px 0;">View Verification</a>
                    <p style="color: #999; font-size: 12px; margin-top: 30px;">Questions? Contact support@vrenum.app</p>
                </div>
            </div>
        </body>
        </html>
        """,
    },
    "low_balance_alert": {
        "subject": "Low Balance Alert - Add Credits Now",
        "html": """
        <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #FF9800 0%, #F57C00 100%); color: white; padding: 40px; text-align: center;">
                    <h1 style="margin: 0; font-size: 28px;">⚠ Low Balance Alert</h1>
                </div>
                <div style="padding: 40px;">
                    <p>Hi {{user_name}},</p>
                    <p>Your account balance is running low. Add credits now to continue verifying.</p>
                    <div style="background: #fff3cd; border: 1px solid #FF9800; border-radius: 8px; padding: 20px; margin: 20px 0;">
                        <p style="margin: 0; color: #666;"><strong>Current Balance:</strong> {{current_balance}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Minimum Recommended:</strong> $5.00</p>
                    </div>
                    <a href="{{wallet_url}}" style="display: inline-block; background: #FF9800; color: white; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-weight: bold; margin: 20px 0;">Add Credits</a>
                    <p style="color: #999; font-size: 12px; margin-top: 30px;">Need help? Contact support@vrenum.app</p>
                </div>
            </div>
        </body>
        </html>
        """,
    },
    "tier_upgrade": {
        "subject": "Plan Upgraded - Welcome to {{tier_name}}",
        "html": """
        <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f5f5; margin: 0; padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #2196F3 0%, #1976D2 100%); color: white; padding: 40px; text-align: center;">
                    <h1 style="margin: 0; font-size: 28px;">🎉 Plan Upgraded</h1>
                </div>
                <div style="padding: 40px;">
                    <p>Hi {{user_name}},</p>
                    <p>Congratulations! You've successfully upgraded to {{tier_name}}.</p>
                    <div style="background: #e3f2fd; border: 1px solid #2196F3; border-radius: 8px; padding: 20px; margin: 20px 0;">
                        <p style="margin: 0; color: #666;"><strong>New Plan:</strong> {{tier_name}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Monthly Cost:</strong> {{monthly_cost}}</p>
                        <p style="margin: 10px 0 0 0; color: #666;"><strong>Monthly Quota:</strong> {{monthly_quota}}</p>
                    </div>
                    <a href="{{dashboard_url}}" style="display: inline-block; background: #2196F3; color: white; padding: 12px 24px; border-radius: 6px; text-decoration: none; font-weight: bold; margin: 20px 0;">View Dashboard</a>
                    <p style="color: #999; font-size: 12px; margin-top: 30px;">Questions? Contact support@vrenum.app</p>
                </div>
            </div>
        </body>
        </html>
        """,
    },
}
