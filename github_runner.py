#!/usr/bin/env python3
"""
GitHub Actions runner for coaching availability monitoring.
Handles state management, change detection, and email notifications.
"""

import os
import json
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Dict, Set
from coaching_checker import CoachingChecker


class GitHubCoachingMonitor:
    """
    Orchestrates coaching availability checking for GitHub Actions.
    Manages state, detects changes, and sends email notifications.
    """

    STATE_FILE = 'notified_classes.json'

    def __init__(self):
        """Initialize the monitor with configuration from environment."""
        self.checker = CoachingChecker()

        # Email configuration from environment variables
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.email_user = os.getenv('EMAIL_USER')
        self.email_password = os.getenv('EMAIL_PASSWORD')
        self.notification_email = os.getenv('NOTIFICATION_EMAIL')

        # Setup logging
        self.logger = logging.getLogger(__name__)

    def load_notified_classes(self) -> Set[str]:
        """
        Load previously notified class IDs from state file.

        Returns:
            Set of class IDs that have been notified about
        """
        if os.path.exists(self.STATE_FILE):
            try:
                with open(self.STATE_FILE, 'r') as f:
                    data = json.load(f)
                    self.logger.info(f"Loaded {len(data)} previously notified classes")
                    return set(data)
            except Exception as e:
                self.logger.error(f"Error loading state file: {e}")
                return set()
        else:
            self.logger.info("No previous state file found, starting fresh")
            return set()

    def save_notified_classes(self, class_ids: Set[str]):
        """
        Save notified class IDs to state file.

        Args:
            class_ids: Set of class IDs to save
        """
        try:
            with open(self.STATE_FILE, 'w') as f:
                json.dump(list(class_ids), f, indent=2)
            self.logger.info(f"Saved {len(class_ids)} class IDs to state file")
        except Exception as e:
            self.logger.error(f"Error saving state file: {e}")

    def flatten_classes(self, classes_by_venue: Dict[str, List[Dict]]) -> List[Dict]:
        """
        Flatten the venue-grouped classes into a single list.

        Args:
            classes_by_venue: Dictionary mapping venue names to class lists

        Returns:
            Flat list of all classes
        """
        all_classes = []
        for venue_name, classes in classes_by_venue.items():
            all_classes.extend(classes)
        return all_classes

    def detect_new_classes(self, current_classes: List[Dict], previously_notified: Set[str]) -> List[Dict]:
        """
        Detect classes that are newly available (not previously notified).

        Args:
            current_classes: List of currently available classes
            previously_notified: Set of previously notified class IDs

        Returns:
            List of newly available classes
        """
        new_classes = []
        for cls in current_classes:
            class_id = cls['id']
            if class_id and class_id not in previously_notified:
                new_classes.append(cls)

        self.logger.info(f"Found {len(new_classes)} newly available classes")
        return new_classes

    def format_availability_email(self, new_classes: List[Dict], all_classes: List[Dict]) -> tuple[str, str]:
        """
        Format an HTML email with coaching availability information.

        Args:
            new_classes: List of newly available classes
            all_classes: List of all currently available classes

        Returns:
            Tuple of (subject, html_body)
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')

        # Email subject
        if new_classes:
            subject = f"🎾 {len(new_classes)} New Tennis Coaching Class(es) Available!"
        else:
            subject = f"🎾 Tennis Coaching Update - {len(all_classes)} Classes Available"

        # Build HTML body
        html_parts = [
            '<html>',
            '<head>',
            '<style>',
            'body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif; background: #f5f7fb; margin: 0; padding: 0; }',
            '.container { max-width: 640px; margin: 0 auto; background: #ffffff; }',
            '.header { background: #00a651; color: #ffffff; padding: 24px; text-align: center; }',
            '.header h1 { margin: 0 0 8px 0; font-size: 24px; font-weight: 600; }',
            '.header .timestamp { opacity: 0.9; font-size: 14px; }',
            '.content { padding: 24px; }',
            '.section { margin-bottom: 32px; }',
            '.section-title { font-size: 18px; font-weight: 600; color: #1a1a1a; margin: 0 0 16px 0; padding-bottom: 8px; border-bottom: 2px solid #00a651; }',
            '.class-card { background: #f8f9fa; border-left: 4px solid #00a651; padding: 16px; margin-bottom: 16px; border-radius: 4px; }',
            '.class-card.new { background: #e8f5e9; border-left-color: #4caf50; }',
            '.class-name { font-size: 16px; font-weight: 600; color: #1a1a1a; margin: 0 0 8px 0; }',
            '.class-detail { font-size: 14px; color: #555; margin: 4px 0; line-height: 1.5; }',
            '.class-detail strong { color: #1a1a1a; }',
            '.badge { display: inline-block; padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: 600; }',
            '.badge.new { background: #4caf50; color: white; }',
            '.badge.intermediate { background: #2196f3; color: white; }',
            '.badge.advanced { background: #f44336; color: white; }',
            '.book-button { display: inline-block; background: #00a651; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: 600; margin-top: 8px; }',
            '.book-button:hover { background: #008a43; }',
            '.footer { background: #f8f9fa; padding: 16px 24px; text-align: center; font-size: 12px; color: #777; border-top: 1px solid #e0e0e0; }',
            '.no-classes { text-align: center; padding: 32px; color: #777; }',
            '</style>',
            '</head>',
            '<body>',
            '<div class="container">',
            f'<div class="header">',
            f'<h1>🎾 Tennis Coaching Availability</h1>',
            f'<div class="timestamp">{timestamp}</div>',
            f'</div>',
            '<div class="content">',
        ]

        # New classes section
        if new_classes:
            html_parts.append('<div class="section">')
            html_parts.append(f'<h2 class="section-title">✨ Newly Available Classes ({len(new_classes)})</h2>')
            for cls in new_classes:
                html_parts.append(self._format_class_card(cls, is_new=True))
            html_parts.append('</div>')

        # All available classes section
        if all_classes:
            html_parts.append('<div class="section">')
            html_parts.append(f'<h2 class="section-title">All Available Classes ({len(all_classes)})</h2>')

            # Group by venue
            by_venue = {}
            for cls in all_classes:
                venue = cls['venue_name']
                if venue not in by_venue:
                    by_venue[venue] = []
                by_venue[venue].append(cls)

            for venue, classes in sorted(by_venue.items()):
                html_parts.append(f'<h3 style="color: #555; font-size: 16px; margin: 16px 0 8px 0;">{venue}</h3>')
                for cls in classes:
                    # Don't show "new" badge for classes already shown above
                    is_new_in_list = cls in new_classes
                    html_parts.append(self._format_class_card(cls, is_new=is_new_in_list))

            html_parts.append('</div>')
        else:
            html_parts.append('<div class="no-classes">')
            html_parts.append('<p>No Intermediate or Advanced classes currently available.</p>')
            html_parts.append('</div>')

        # Footer
        html_parts.extend([
            '</div>',
            '<div class="footer">',
            '<p>Monitoring: St Johns Park, Poplar Rec Ground, Ropemakers Field</p>',
            '<p>Checking 3 times daily for Intermediate and Advanced adult classes</p>',
            '<p style="margin-top: 8px; color: #999;">🤖 Generated with Claude Code</p>',
            '</div>',
            '</div>',
            '</body>',
            '</html>'
        ])

        html_body = ''.join(html_parts)
        return subject, html_body

    def _format_class_card(self, cls: Dict, is_new: bool = False) -> str:
        """
        Format a single class card for the email.

        Args:
            cls: Class information dictionary
            is_new: Whether this is a newly available class

        Returns:
            HTML string for the class card
        """
        card_class = 'class-card new' if is_new else 'class-card'

        parts = [f'<div class="{card_class}">']

        # Class name with badges
        parts.append('<div class="class-name">')
        if is_new:
            parts.append('<span class="badge new">NEW</span> ')

        # Level badge
        level = cls['level'].lower()
        parts.append(f'<span class="badge {level}">{cls["level"]}</span> ')
        parts.append(cls['name'])
        parts.append('</div>')

        # Venue
        parts.append(f'<div class="class-detail"><strong>📍 Venue:</strong> {cls["venue_name"]}</div>')

        # Location
        if cls['location']:
            parts.append(f'<div class="class-detail"><strong>Location:</strong> {cls["location"]}</div>')

        # Schedule
        if cls['schedule']:
            # Clean up the schedule text
            schedule = ' '.join(cls['schedule'].split())
            parts.append(f'<div class="class-detail"><strong>📅 Schedule:</strong> {schedule}</div>')

        # Remaining sessions
        if cls['remaining_sessions']:
            parts.append(f'<div class="class-detail"><strong>⏱️ Remaining:</strong> {cls["remaining_sessions"]} sessions</div>')

        # Cost
        if cls['cost']:
            parts.append(f'<div class="class-detail"><strong>💰 Cost:</strong> {cls["cost"]} per session</div>')

        # Coaches
        if cls['coaches']:
            coaches_str = ', '.join(cls['coaches'])
            parts.append(f'<div class="class-detail"><strong>👨‍🏫 Coached by:</strong> {coaches_str}</div>')

        # Booking button
        if cls['booking_url']:
            parts.append(f'<a href="{cls["booking_url"]}" class="book-button">Book Now</a>')

        parts.append('</div>')

        return ''.join(parts)

    def send_notification(self, subject: str, html_body: str):
        """
        Send email notification.

        Args:
            subject: Email subject
            html_body: HTML email body
        """
        if not all([self.email_user, self.email_password, self.notification_email]):
            self.logger.warning("Email configuration incomplete, skipping notification")
            return

        try:
            self.logger.info(f"Sending email notification to {self.notification_email}")

            msg = MIMEMultipart('alternative')
            msg['From'] = self.email_user
            msg['To'] = self.notification_email
            msg['Subject'] = subject

            # Attach HTML body
            html_part = MIMEText(html_body, 'html')
            msg.attach(html_part)

            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_user, self.email_password)
                server.sendmail(self.email_user, self.notification_email, msg.as_string())

            self.logger.info("Email sent successfully")

        except Exception as e:
            self.logger.error(f"Failed to send email: {e}", exc_info=True)

    def run_check(self):
        """
        Main orchestration method - checks availability and sends notifications.
        """
        self.logger.info("=== Starting Coaching Availability Check ===")
        self.logger.info(f"Timestamp: {datetime.now().isoformat()}")

        try:
            # Load previous state
            previously_notified = self.load_notified_classes()
            self.logger.info(f"Previously notified about {len(previously_notified)} classes")

            # Check current availability
            self.logger.info("\nChecking current availability...")
            classes_by_venue = self.checker.get_all_available_classes()

            # Flatten to single list
            all_classes = self.flatten_classes(classes_by_venue)
            self.logger.info(f"Found {len(all_classes)} total available classes")

            # Detect new classes
            new_classes = self.detect_new_classes(all_classes, previously_notified)

            # Prepare notification
            if new_classes or all_classes:
                subject, html_body = self.format_availability_email(new_classes, all_classes)

                # Send email (only if there are new classes OR this is first run)
                if new_classes or len(previously_notified) == 0:
                    self.send_notification(subject, html_body)
                    self.logger.info("Notification sent")
                else:
                    self.logger.info("No new classes, skipping email notification")

                # Update state with all currently available class IDs
                current_class_ids = {cls['id'] for cls in all_classes if cls['id']}

                # Merge with previously notified to maintain history
                # This prevents re-notifying about classes that come back
                updated_state = previously_notified | current_class_ids
                self.save_notified_classes(updated_state)

            else:
                self.logger.info("No classes currently available")

            self.logger.info("=== Check Complete ===")

        except Exception as e:
            self.logger.error(f"Error during check: {e}", exc_info=True)

            # Send error notification
            if self.email_user and self.notification_email:
                error_subject = "🚨 Tennis Coaching Monitor - Error"
                error_body = f"""
                <html>
                <body style="font-family: Arial, sans-serif; padding: 20px;">
                    <h2 style="color: #f44336;">Error During Availability Check</h2>
                    <p><strong>Timestamp:</strong> {datetime.now().isoformat()}</p>
                    <p><strong>Error:</strong></p>
                    <pre style="background: #f5f5f5; padding: 12px; border-radius: 4px;">{str(e)}</pre>
                    <p>The monitoring script encountered an error. Please check the logs.</p>
                </body>
                </html>
                """
                try:
                    self.send_notification(error_subject, error_body)
                except:
                    pass  # Don't fail if error notification fails

            raise


def main():
    """Main entry point for GitHub Actions."""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('coaching_monitor.log'),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger(__name__)
    logger.info("GitHub Coaching Monitor starting...")

    try:
        monitor = GitHubCoachingMonitor()
        monitor.run_check()
        logger.info("Monitor completed successfully")

    except Exception as e:
        logger.error(f"Monitor failed: {e}", exc_info=True)
        exit(1)


if __name__ == "__main__":
    main()
