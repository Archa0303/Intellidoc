"""
Workflow Routes
Handles workflow configuration and management
"""
from flask import Blueprint, request, jsonify
from datetime import datetime
import uuid

workflow_bp = Blueprint('workflow', __name__)

# Store saved workflows in memory (use database in production)
saved_workflows = {}

# Default workflow presets (matching frontend)
WORKFLOW_PRESETS = {
    'basic': {
        'name': 'Basic Extraction',
        'description': 'Simple OCR and field extraction',
        'steps': ['ocr', 'classification', 'field_extraction', 'validation']
    },
    'standard': {
        'name': 'Standard Verification',
        'description': 'Extraction with security checks',
        'steps': ['ocr', 'classification', 'field_extraction', 'face_detection', 'tampering_detection', 'validation', 'scoring']
    },
    'full': {
        'name': 'Full Security',
        'description': 'Complete verification pipeline',
        'steps': ['ocr', 'classification', 'field_extraction', 'face_detection', 'tampering_detection', 'qr_validation', 'deepfake_detection', 'encryption', 'validation', 'cross_validation', 'scoring']
    },
    'interview': {
        'name': 'Interview Mode',
        'description': 'Optimized for candidate verification',
        'steps': ['ocr', 'classification', 'field_extraction', 'face_detection', 'tampering_detection', 'validation', 'cross_validation', 'scoring']
    },
    'exam': {
        'name': 'Exam Mode',
        'description': 'Admit card and ID verification',
        'steps': ['ocr', 'classification', 'field_extraction', 'face_detection', 'qr_validation', 'validation', 'cross_validation', 'scoring']
    }
}

# Map frontend step IDs to backend step IDs
STEP_MAPPING = {
    'ocr': 'ocr',
    'classify': 'classification',
    'extract_fields': 'field_extraction',
    'face_detection': 'face_detection',
    'tampering_check': 'tampering_detection',
    'qr_scan': 'qr_validation',
    'deepfake_check': 'deepfake_detection',
    'encryption': 'encryption',
    'validation': 'validation',
    'cross_validation': 'cross_validation',
    'scoring': 'scoring'
}


@workflow_bp.route('/workflow/presets', methods=['GET'])
def get_presets():
    """
    Get available workflow presets
    GET /api/workflow/presets
    """
    presets = []
    for preset_id, preset_data in WORKFLOW_PRESETS.items():
        presets.append({
            'id': preset_id,
            **preset_data
        })
    
    return jsonify({
        'success': True,
        'presets': presets
    }), 200


@workflow_bp.route('/workflow/steps', methods=['GET'])
def get_available_steps():
    """
    Get all available workflow steps
    GET /api/workflow/steps
    """
    steps = [
        {
            'id': 'ocr',
            'name': 'OCR Extraction',
            'description': 'Extract text from document using AI-powered OCR',
            'category': 'extraction',
            'required': True
        },
        {
            'id': 'classification',
            'name': 'Document Classification',
            'description': 'Automatically identify document type',
            'category': 'extraction',
            'required': True
        },
        {
            'id': 'field_extraction',
            'name': 'Field Extraction',
            'description': 'Extract structured fields based on document type',
            'category': 'extraction',
            'required': True
        },
        {
            'id': 'face_detection',
            'name': 'Face Detection',
            'description': 'Detect and extract face from ID documents',
            'category': 'security',
            'required': False
        },
        {
            'id': 'tampering_detection',
            'name': 'Tampering Detection',
            'description': 'Check for document manipulation using ELA',
            'category': 'security',
            'required': False
        },
        {
            'id': 'qr_validation',
            'name': 'QR Code Validation',
            'description': 'Extract and validate QR code data',
            'category': 'security',
            'required': False
        },
        {
            'id': 'deepfake_detection',
            'name': 'Deepfake Detection',
            'description': 'Detect AI-generated or manipulated faces',
            'category': 'security',
            'required': False
        },
        {
            'id': 'encryption',
            'name': 'Encrypt Sensitive Data',
            'description': 'Encrypt sensitive fields with AES-256',
            'category': 'security',
            'required': False
        },
        {
            'id': 'validation',
            'name': 'Field Validation',
            'description': 'Validate extracted fields against rules',
            'category': 'validation',
            'required': False
        },
        {
            'id': 'cross_validation',
            'name': 'Cross-Document Validation',
            'description': 'Match data across multiple documents',
            'category': 'validation',
            'required': False
        },
        {
            'id': 'scoring',
            'name': 'Confidence Scoring',
            'description': 'Calculate overall verification confidence',
            'category': 'validation',
            'required': False
        }
    ]
    
    return jsonify({
        'success': True,
        'steps': steps
    }), 200


@workflow_bp.route('/workflow/save', methods=['POST'])
def save_workflow():
    """
    Save a custom workflow configuration
    POST /api/workflow/save
    Body: { "name": "My Workflow", "steps": ["ocr", "classify", ...] }
    """
    data = request.get_json() or {}
    name = data.get('name', 'Custom Workflow')
    steps = data.get('steps', [])
    
    if not steps:
        return jsonify({
            'success': False,
            'error': 'No workflow steps provided'
        }), 400
    
    # Map frontend step IDs to backend IDs
    backend_steps = []
    for step in steps:
        mapped = STEP_MAPPING.get(step, step)
        backend_steps.append(mapped)
    
    # Generate workflow ID
    workflow_id = str(uuid.uuid4())
    
    # Save workflow
    saved_workflows[workflow_id] = {
        'id': workflow_id,
        'name': name,
        'steps': backend_steps,
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }
    
    return jsonify({
        'success': True,
        'workflow_id': workflow_id,
        'name': name,
        'steps': backend_steps,
        'message': f'Workflow "{name}" saved successfully'
    }), 200


@workflow_bp.route('/workflow/<workflow_id>', methods=['GET'])
def get_workflow(workflow_id):
    """
    Get a saved workflow by ID
    GET /api/workflow/<workflow_id>
    """
    # Check presets first
    if workflow_id in WORKFLOW_PRESETS:
        preset = WORKFLOW_PRESETS[workflow_id]
        return jsonify({
            'success': True,
            'workflow': {
                'id': workflow_id,
                'is_preset': True,
                **preset
            }
        }), 200
    
    # Check saved workflows
    if workflow_id not in saved_workflows:
        return jsonify({
            'success': False,
            'error': 'Workflow not found'
        }), 404
    
    return jsonify({
        'success': True,
        'workflow': saved_workflows[workflow_id]
    }), 200


@workflow_bp.route('/workflow/<workflow_id>', methods=['DELETE'])
def delete_workflow(workflow_id):
    """
    Delete a saved workflow
    DELETE /api/workflow/<workflow_id>
    """
    if workflow_id in WORKFLOW_PRESETS:
        return jsonify({
            'success': False,
            'error': 'Cannot delete preset workflows'
        }), 400
    
    if workflow_id not in saved_workflows:
        return jsonify({
            'success': False,
            'error': 'Workflow not found'
        }), 404
    
    del saved_workflows[workflow_id]
    
    return jsonify({
        'success': True,
        'message': 'Workflow deleted successfully'
    }), 200


@workflow_bp.route('/workflow/list', methods=['GET'])
def list_workflows():
    """
    List all saved workflows
    GET /api/workflow/list
    """
    workflows = []
    
    # Add presets
    for preset_id, preset_data in WORKFLOW_PRESETS.items():
        workflows.append({
            'id': preset_id,
            'is_preset': True,
            **preset_data
        })
    
    # Add saved workflows
    for workflow_id, workflow_data in saved_workflows.items():
        workflows.append({
            'is_preset': False,
            **workflow_data
        })
    
    return jsonify({
        'success': True,
        'workflows': workflows,
        'total': len(workflows)
    }), 200


@workflow_bp.route('/workflow/validate', methods=['POST'])
def validate_workflow():
    """
    Validate a workflow configuration
    POST /api/workflow/validate
    Body: { "steps": ["ocr", "classify", ...] }
    """
    data = request.get_json() or {}
    steps = data.get('steps', [])
    
    if not steps:
        return jsonify({
            'success': False,
            'valid': False,
            'error': 'No workflow steps provided'
        }), 400
    
    # Check for required steps
    required_steps = ['ocr', 'classification', 'field_extraction']
    mapped_steps = [STEP_MAPPING.get(s, s) for s in steps]
    
    missing_required = []
    for req in required_steps:
        if req not in mapped_steps:
            missing_required.append(req)
    
    if missing_required:
        return jsonify({
            'success': True,
            'valid': False,
            'missing_required': missing_required,
            'message': f'Missing required steps: {", ".join(missing_required)}'
        }), 200
    
    # Validate step order (OCR should come before extraction, etc.)
    warnings = []
    
    ocr_index = mapped_steps.index('ocr') if 'ocr' in mapped_steps else -1
    extract_index = mapped_steps.index('field_extraction') if 'field_extraction' in mapped_steps else -1
    
    if ocr_index > extract_index and extract_index >= 0:
        warnings.append('OCR should come before Field Extraction')
    
    return jsonify({
        'success': True,
        'valid': True,
        'warnings': warnings,
        'steps': mapped_steps,
        'message': 'Workflow is valid'
    }), 200
