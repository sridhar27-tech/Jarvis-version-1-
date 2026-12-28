from typing import List, Dict
import smtplib
from email.mime.text import MIMEText

class NotificationService:
    def __init__(self, smtp_host: str, smtp_port: int):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
    
    def send_email(self, to_addr: str, subject: str, body: str):
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['To'] = to_addr
        # Send email logic here
    
    def notify_admins(self, message: str):
        # Notify system administrators
        pass
