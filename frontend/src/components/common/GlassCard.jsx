import React from 'react';
import { motion } from 'framer-motion';
import './GlassCard.css';

const GlassCard = ({ 
  children, 
  className = '', 
  variant = 'default',
  hover = true,
  glow = false,
  gradient = false,
  onClick,
  animate = true,
  delay = 0,
  ...props 
}) => {
  const variants = {
    hidden: { opacity: 0, y: 20 },
    visible: { 
      opacity: 1, 
      y: 0,
      transition: {
        duration: 0.5,
        delay,
        ease: 'easeOut'
      }
    }
  };

  const hoverEffect = hover ? {
    scale: 1.02,
    transition: { duration: 0.2 }
  } : {};

  const classNames = [
    'glass-card-component',
    `glass-card--${variant}`,
    hover && 'glass-card--hover',
    glow && 'glass-card--glow',
    gradient && 'glass-card--gradient',
    onClick && 'glass-card--clickable',
    className
  ].filter(Boolean).join(' ');

  if (!animate) {
    return (
      <div className={classNames} onClick={onClick} {...props}>
        {gradient && <div className="glass-card-gradient-border" />}
        <div className="glass-card-content">
          {children}
        </div>
      </div>
    );
  }

  return (
    <motion.div 
      className={classNames}
      variants={variants}
      initial="hidden"
      animate="visible"
      whileHover={hoverEffect}
      onClick={onClick}
      {...props}
    >
      {gradient && <div className="glass-card-gradient-border" />}
      <div className="glass-card-content">
        {children}
      </div>
    </motion.div>
  );
};

export const GlassCardHeader = ({ children, className = '' }) => (
  <div className={`glass-card-header ${className}`}>
    {children}
  </div>
);

export const GlassCardTitle = ({ children, className = '' }) => (
  <h3 className={`glass-card-title ${className}`}>
    {children}
  </h3>
);

export const GlassCardDescription = ({ children, className = '' }) => (
  <p className={`glass-card-description ${className}`}>
    {children}
  </p>
);

export const GlassCardBody = ({ children, className = '' }) => (
  <div className={`glass-card-body ${className}`}>
    {children}
  </div>
);

export const GlassCardFooter = ({ children, className = '' }) => (
  <div className={`glass-card-footer ${className}`}>
    {children}
  </div>
);

export default GlassCard;
