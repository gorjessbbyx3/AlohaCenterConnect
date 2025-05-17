def send_payment_confirmation(to_email, client_name, amount, payment_method, transaction_id=None):
    """
    Send a payment confirmation email
    
    Args:
        to_email (str): Client email address
        client_name (str): Client name
        amount (float): Payment amount
        payment_method (str): Payment method used
        transaction_id (str, optional): Transaction ID
        
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    subject = "Payment Confirmation - Aloha Light Center"
    
    # Format amount as currency
    formatted_amount = f"${amount:.2f}"
    transaction_text = f" (Transaction #{transaction_id})" if transaction_id else ""
    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; padding: 20px; max-width: 600px;">
        <h2 style="color: #3a7563;">Payment Confirmation</h2>
        <p>Dear {client_name},</p>
        <p>Thank you for your payment to Aloha Light Center. Your payment details are:</p>
        <div style="background-color: #f5f5f5; padding: 15px; border-left: 4px solid #3a7563; margin: 15px 0;">
            <p><strong>Amount:</strong> {formatted_amount}</p>
            <p><strong>Payment Method:</strong> {payment_method.upper()}</p>
            <p><strong>Date:</strong> {datetime.now().strftime("%B %d, %Y")}</p>
            <p><strong>Reference:</strong> {transaction_id if transaction_id else "N/A"}</p>
        </div>
        <p>If you have any questions about this payment, please contact us.</p>
        <p>Thank you for choosing Aloha Light Center for your wellness journey!</p>
        <p>Warm regards,<br>Aloha Light Center Team</p>
    </div>
    """
    
    text_content = f"""
    PAYMENT CONFIRMATION
    
    Dear {client_name},
    
    Thank you for your payment to Aloha Light Center. Your payment details are:
    
    Amount: {formatted_amount}
    Payment Method: {payment_method.upper()}
    Date: {datetime.now().strftime("%B %d, %Y")}
    Reference: {transaction_id if transaction_id else "N/A"}
    
    If you have any questions about this payment, please contact us.
    
    Thank you for choosing Aloha Light Center for your wellness journey!
    
    Warm regards,
    Aloha Light Center Team
    """
    
    return send_email(to_email, subject, html_content, text_content)