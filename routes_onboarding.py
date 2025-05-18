"""
Onboarding Tutorial Routes for Aloha Light Center

This module provides routes for managing the interactive onboarding tutorial.
"""

from flask import Blueprint, jsonify, request, render_template, redirect, url_for, flash
from app import app, db

# Create a blueprint for onboarding routes
onboarding_bp = Blueprint('onboarding', __name__, url_prefix='/onboarding')

@onboarding_bp.route('/reset', methods=['POST'])
def reset_onboarding():
    """Reset the onboarding tutorial for the current user"""
    try:
        # This endpoint will be called via AJAX to reset the tutorial state
        # The actual reset is handled by JavaScript that clears localStorage
        return jsonify({'success': True, 'message': 'Onboarding tutorial has been reset'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@onboarding_bp.route('/show/<path:page>', methods=['GET'])
def show_onboarding(page):
    """
    Show the onboarding tutorial for a specific page
    
    Args:
        page (str): The page name to show the tutorial for
    """
    try:
        # Redirect to the requested page with a query parameter to trigger the tutorial
        target_url = f'/{page}?showOnboarding=true'
        return redirect(target_url)
    except Exception as e:
        flash(f'Error showing onboarding tutorial: {str(e)}', 'error')
        return redirect(url_for('dashboard'))