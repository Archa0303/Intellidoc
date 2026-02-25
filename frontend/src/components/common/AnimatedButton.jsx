import React from 'react';
import { motion } from 'framer-motion';
import './AnimatedButton.css';

const AnimatedButton = ({
  children,
  variant = 'primary',
  size = 'md',
  icon,
  iconPosition = 'left',
  loading = false,
  disabled = false,
  fullWidth = false,
  onClick,
  type = 'button',
  className = '',
  ...props
}) => {
  const classNames = [
    'animated-button',
    `animated-button--${variant}`,
    `animated-button--${size}`,
    fullWidth && 'animated-button--full-width',
    loading && 'animated-button--loading',
    disabled && 'animated-button--disabled',
    className
  ].filter(Boolean).join(' ');

  return (
    <motion.button
      type={type}
      className={classNames}
      onClick={onClick}
      disabled={disabled || loading}
      whileHover={{ scale: disabled ? 1 : 1.02 }}
      whileTap={{ scale: disabled ? 1 : 0.98 }}
      {...props}
    >
      <span className="button-background" />
      <span className="button-content">
        {loading ? (
          <span className="button-loader">
            <svg className="spinner" viewBox="0 0 24 24">
              <circle 
                className="spinner-circle" 
                cx="12" 
                cy="12" 
                r="10" 
                fill="none" 
                strokeWidth="3"
              />
            </svg>
          </span>
        ) : (
          <>
            {icon && iconPosition === 'left' && (
              <span className="button-icon button-icon--left">{icon}</span>
            )}
            <span className="button-text">{children}</span>
            {icon && iconPosition === 'right' && (
              <span className="button-icon button-icon--right">{icon}</span>
            )}
          </>
        )}
      </span>
      <span className="button-shine" />
    </motion.button>
  );
};

export const IconButton = ({
  children,
  variant = 'ghost',
  size = 'md',
  onClick,
  disabled = false,
  className = '',
  tooltip,
  ...props
}) => {
  const classNames = [
    'icon-button',
    `icon-button--${variant}`,
    `icon-button--${size}`,
    disabled && 'icon-button--disabled',
    className
  ].filter(Boolean).join(' ');

  return (
    <motion.button
      className={classNames}
      onClick={onClick}
      disabled={disabled}
      whileHover={{ scale: disabled ? 1 : 1.1 }}
      whileTap={{ scale: disabled ? 1 : 0.9 }}
      title={tooltip}
      {...props}
    >
      {children}
    </motion.button>
  );
};

export default AnimatedButton;
