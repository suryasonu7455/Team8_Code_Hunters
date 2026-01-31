"""Demo routes.

This project has been simplified to focus on **new user enrollment** and
**face-based identity verification** only.

Demo seeding (predefined users like Rahul/Priya, and entry points like Gate/Parking)
is intentionally removed/disabled.
"""

from flask import Blueprint, jsonify

demo_bp = Blueprint('demo', __name__)


@demo_bp.route('/seed', methods=['POST'])
def seed_demo():
    return jsonify({'error': 'Demo seeding removed from this build'}), 410


@demo_bp.route('/reset', methods=['POST'])
def reset_demo():
    return jsonify({'error': 'Demo reset removed from this build'}), 410
