#!/usr/bin/env python3
"""
Error Handler for Intel HSDES Integration
Provides comprehensive error handling, logging, and recovery mechanisms
"""
import logging
import traceback
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum

class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class ErrorCategory(Enum):
    """Error categories for classification"""
    API_ERROR = "API_ERROR"
    AUTHENTICATION_ERROR = "AUTHENTICATION_ERROR"
    NETWORK_ERROR = "NETWORK_ERROR"
    DATA_PROCESSING_ERROR = "DATA_PROCESSING_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    UNKNOWN_ERROR = "UNKNOWN_ERROR"

class ErrorHandler:
    """
    Comprehensive error handler for HSDES operations
    Provides logging, classification, and recovery mechanisms
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize error handler
        
        Args:
            config: Configuration for error handling
        """
        self.config = config or {}
        self.log_level = config.get('log_level', 'INFO')
        self.enable_recovery = config.get('enable_recovery', True)
        self.max_retry_attempts = config.get('max_retry_attempts', 3)
        self.error_history = []
        self.max_history_size = config.get('max_history_size', 1000)
        
        # Setup logger
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(getattr(logging, self.log_level.upper()))
        
        # Error patterns for classification
        self.error_patterns = {
            ErrorCategory.API_ERROR: [
                'api error', 'http', 'status code', 'response error',
                'server error', 'bad request', 'not found'
            ],
            ErrorCategory.AUTHENTICATION_ERROR: [
                'authentication', 'authorization', 'token', 'credentials',
                'unauthorized', 'forbidden', 'access denied'
            ],
            ErrorCategory.NETWORK_ERROR: [
                'connection', 'timeout', 'network', 'socket',
                'dns', 'connectivity', 'unreachable'
            ],
            ErrorCategory.DATA_PROCESSING_ERROR: [
                'parsing', 'json', 'xml', 'data format', 'encoding',
                'serialization', 'deserialization'
            ],
            ErrorCategory.VALIDATION_ERROR: [
                'validation', 'invalid', 'required field', 'format error',
                'schema', 'constraint'
            ],
            ErrorCategory.CONFIGURATION_ERROR: [
                'configuration', 'config', 'missing parameter',
                'environment', 'setup'
            ]
        }
        
        self.logger.info("Error handler initialized")
    
    def handle_error(self, error: Exception, context: Dict[str, Any] = None,
                    operation: str = None, hsd_id: str = None) -> Dict[str, Any]:
        """
        Handle an error with comprehensive logging and classification
        
        Args:
            error: The exception that occurred
            context: Additional context information
            operation: The operation that failed
            hsd_id: HSD ID if applicable
            
        Returns:
            Error information dictionary
        """
        try:
            # Create error record
            error_record = {
                'timestamp': datetime.now().isoformat(),
                'error_type': type(error).__name__,
                'error_message': str(error),
                'operation': operation,
                'hsd_id': hsd_id,
                'context': context or {},
                'traceback': traceback.format_exc(),
                'severity': self._determine_severity(error),
                'category': self._classify_error(error),
                'recovery_suggestion': self._suggest_recovery(error),
                'retry_recommended': self._should_retry(error)
            }
            
            # Log the error
            self._log_error(error_record)
            
            # Add to history
            self._add_to_history(error_record)
            
            # Return processed error info
            return {
                'error': True,
                'error_code': error_record['category'].value,
                'error_message': error_record['error_message'],
                'severity': error_record['severity'].value,
                'operation': operation,
                'hsd_id': hsd_id,
                'recovery_suggestion': error_record['recovery_suggestion'],
                'retry_recommended': error_record['retry_recommended'],
                'timestamp': error_record['timestamp']
            }
            
        except Exception as meta_error:
            # Error in error handling - log and return basic info
            self.logger.critical(f"Error in error handler: {meta_error}")
            return {
                'error': True,
                'error_code': 'ERROR_HANDLER_FAILURE',
                'error_message': str(error),
                'severity': 'HIGH',
                'operation': operation,
                'hsd_id': hsd_id,
                'timestamp': datetime.now().isoformat()
            }
    
    def _determine_severity(self, error: Exception) -> ErrorSeverity:
        """Determine error severity based on error type and message"""
        error_message = str(error).lower()
        error_type = type(error).__name__
        
        # Critical errors
        if any(keyword in error_message for keyword in [
            'critical', 'fatal', 'system failure', 'corrupted'
        ]):
            return ErrorSeverity.CRITICAL
        
        # High severity errors
        if any(keyword in error_message for keyword in [
            'authentication failed', 'access denied', 'security',
            'unauthorized', 'forbidden'
        ]) or error_type in ['SecurityError', 'PermissionError']:
            return ErrorSeverity.HIGH
        
        # Medium severity errors
        if any(keyword in error_message for keyword in [
            'timeout', 'connection', 'network', 'server error'
        ]) or error_type in ['ConnectionError', 'TimeoutError', 'HTTPError']:
            return ErrorSeverity.MEDIUM
        
        # Default to low severity
        return ErrorSeverity.LOW
    
    def _classify_error(self, error: Exception) -> ErrorCategory:
        """Classify error into appropriate category"""
        error_message = str(error).lower()
        error_type = type(error).__name__.lower()
        
        # Check each category
        for category, patterns in self.error_patterns.items():
            if any(pattern in error_message or pattern in error_type for pattern in patterns):
                return category
        
        # Default to unknown
        return ErrorCategory.UNKNOWN_ERROR
    
    def _suggest_recovery(self, error: Exception) -> str:
        """Suggest recovery actions based on error type"""
        error_message = str(error).lower()
        category = self._classify_error(error)
        
        if category == ErrorCategory.AUTHENTICATION_ERROR:
            return "Check HSDES token and credentials. Verify token is not expired."
        
        elif category == ErrorCategory.NETWORK_ERROR:
            return "Check network connectivity. Verify proxy settings if behind corporate firewall."
        
        elif category == ErrorCategory.API_ERROR:
            if 'not found' in error_message:
                return "Verify HSD ID exists and is accessible with current permissions."
            elif 'rate limit' in error_message:
                return "Wait before making more requests. Consider implementing rate limiting."
            else:
                return "Check HSDES API status. Verify request parameters are correct."
        
        elif category == ErrorCategory.DATA_PROCESSING_ERROR:
            return "Check data format and encoding. Verify API response structure."
        
        elif category == ErrorCategory.VALIDATION_ERROR:
            return "Verify input parameters meet required format and constraints."
        
        elif category == ErrorCategory.CONFIGURATION_ERROR:
            return "Check configuration settings and environment variables."
        
        else:
            return "Review error details and context. Check logs for additional information."
    
    def _should_retry(self, error: Exception) -> bool:
        """Determine if operation should be retried"""
        error_message = str(error).lower()
        category = self._classify_error(error)
        
        # Don't retry authentication errors
        if category == ErrorCategory.AUTHENTICATION_ERROR:
            return False
        
        # Don't retry validation errors
        if category == ErrorCategory.VALIDATION_ERROR:
            return False
        
        # Don't retry if HSD not found
        if 'not found' in error_message or '404' in error_message:
            return False
        
        # Retry network and temporary API errors
        if category in [ErrorCategory.NETWORK_ERROR, ErrorCategory.API_ERROR]:
            if any(keyword in error_message for keyword in [
                'timeout', 'connection', 'temporary', 'server error', '5'
            ]):
                return True
        
        return False
    
    def _log_error(self, error_record: Dict[str, Any]):
        """Log error based on severity"""
        severity = error_record['severity']
        operation = error_record.get('operation', 'Unknown')
        error_message = error_record['error_message']
        hsd_id = error_record.get('hsd_id', '')
        
        log_message = f"Operation: {operation}"
        if hsd_id:
            log_message += f" | HSD: {hsd_id}"
        log_message += f" | Error: {error_message}"
        
        if severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message)
        elif severity == ErrorSeverity.HIGH:
            self.logger.error(log_message)
        elif severity == ErrorSeverity.MEDIUM:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
        
        # Log full traceback for high severity errors
        if severity in [ErrorSeverity.CRITICAL, ErrorSeverity.HIGH]:
            self.logger.debug(f"Traceback: {error_record['traceback']}")
    
    def _add_to_history(self, error_record: Dict[str, Any]):
        """Add error to history with size management"""
        self.error_history.append(error_record)
        
        # Maintain history size
        if len(self.error_history) > self.max_history_size:
            self.error_history = self.error_history[-self.max_history_size:]
    
    def get_error_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """Get error statistics for specified time period"""
        try:
            cutoff_time = datetime.now().timestamp() - (hours * 3600)
            recent_errors = []
            
            for error in self.error_history:
                error_time = datetime.fromisoformat(error['timestamp']).timestamp()
                if error_time >= cutoff_time:
                    recent_errors.append(error)
            
            if not recent_errors:
                return {
                    'period_hours': hours,
                    'total_errors': 0,
                    'error_rate': 0.0,
                    'severity_distribution': {},
                    'category_distribution': {},
                    'most_common_operations': [],
                    'recovery_success_rate': 0.0
                }
            
            # Calculate statistics
            severity_counts = {}
            category_counts = {}
            operation_counts = {}
            
            for error in recent_errors:
                # Severity distribution
                severity = error['severity'].value if hasattr(error['severity'], 'value') else str(error['severity'])
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
                
                # Category distribution
                category = error['category'].value if hasattr(error['category'], 'value') else str(error['category'])
                category_counts[category] = category_counts.get(category, 0) + 1
                
                # Operation counts
                operation = error.get('operation', 'Unknown')
                operation_counts[operation] = operation_counts.get(operation, 0) + 1
            
            # Most common operations (top 5)
            most_common_operations = sorted(operation_counts.items(), 
                                          key=lambda x: x[1], reverse=True)[:5]
            
            return {
                'period_hours': hours,
                'total_errors': len(recent_errors),
                'error_rate': len(recent_errors) / hours,
                'severity_distribution': severity_counts,
                'category_distribution': category_counts,
                'most_common_operations': most_common_operations,
                'sample_errors': recent_errors[:5]  # Recent 5 errors as samples
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating statistics: {e}")
            return {'error': f'Statistics calculation failed: {str(e)}'}
    
    def create_user_friendly_error(self, error_info: Dict[str, Any]) -> str:
        """Create user-friendly error message"""
        try:
            operation = error_info.get('operation', 'operation')
            hsd_id = error_info.get('hsd_id', '')
            severity = error_info.get('severity', 'UNKNOWN')
            error_message = error_info.get('error_message', 'Unknown error')
            recovery_suggestion = error_info.get('recovery_suggestion', '')
            
            # Create base message
            if hsd_id:
                user_message = f"Error accessing HSD {hsd_id}: "
            else:
                user_message = f"Error during {operation}: "
            
            # Add appropriate message based on error code
            error_code = error_info.get('error_code', '')
            
            if error_code == 'AUTHENTICATION_ERROR':
                user_message += "Authentication failed. Please check your HSDES credentials."
            elif error_code == 'API_ERROR':
                if 'not found' in error_message.lower():
                    user_message += "HSD not found or access denied."
                else:
                    user_message += "HSDES API error occurred."
            elif error_code == 'NETWORK_ERROR':
                user_message += "Network connection problem."
            elif error_code == 'DATA_PROCESSING_ERROR':
                user_message += "Data processing error."
            else:
                user_message += "An unexpected error occurred."
            
            # Add recovery suggestion if available
            if recovery_suggestion:
                user_message += f"\n\nSuggestion: {recovery_suggestion}"
            
            # Add retry information
            if error_info.get('retry_recommended'):
                user_message += "\n\nThis error may be temporary - you can try again."
            
            return user_message
            
        except Exception as e:
            return f"Error processing error information: {str(e)}"
    
    def reset_history(self):
        """Reset error history"""
        self.error_history = []
        self.logger.info("Error history reset")
    
    def export_error_log(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Export error log for specified time period"""
        try:
            cutoff_time = datetime.now().timestamp() - (hours * 3600)
            recent_errors = []
            
            for error in self.error_history:
                error_time = datetime.fromisoformat(error['timestamp']).timestamp()
                if error_time >= cutoff_time:
                    # Remove sensitive information
                    exported_error = {
                        'timestamp': error['timestamp'],
                        'error_type': error['error_type'],
                        'error_message': error['error_message'],
                        'operation': error.get('operation'),
                        'hsd_id': error.get('hsd_id'),
                        'severity': error['severity'].value if hasattr(error['severity'], 'value') else str(error['severity']),
                        'category': error['category'].value if hasattr(error['category'], 'value') else str(error['category']),
                        'recovery_suggestion': error['recovery_suggestion']
                    }
                    recent_errors.append(exported_error)
            
            return recent_errors
            
        except Exception as e:
            self.logger.error(f"Error exporting log: {e}")
            return []
