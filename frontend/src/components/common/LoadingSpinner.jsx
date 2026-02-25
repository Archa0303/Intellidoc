import React from 'react';
import { motion } from 'framer-motion';
import './LoadingSpinner.css';

const LoadingSpinner = ({ 
  size = 'md', 
  variant = 'default',
  text,
  fullScreen = false,
  overlay = false 
}) => {
  const content = (
    <div className={`loading-spinner loading-spinner--${size} loading-spinner--${variant}`}>
      {variant === 'default' && <DefaultSpinner />}
      {variant === 'dots' && <DotsSpinner />}
      {variant === 'pulse' && <PulseSpinner />}
      {variant === 'scan' && <ScanSpinner />}
      {variant === 'ai' && <AISpinner />}
      {text && (
        <motion.p 
          className="loading-text"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
        >
          {text}
        </motion.p>
      )}
    </div>
  );

  if (fullScreen) {
    return (
      <div className="loading-fullscreen">
        {content}
      </div>
    );
  }

  if (overlay) {
    return (
      <motion.div 
        className="loading-overlay"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
      >
        {content}
      </motion.div>
    );
  }

  return content;
};

const DefaultSpinner = () => (
  <div className="spinner-default">
    <svg viewBox="0 0 50 50">
      <defs>
        <linearGradient id="spinner-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#06b6d4" />
        </linearGradient>
      </defs>
      <circle 
        className="spinner-track" 
        cx="25" 
        cy="25" 
        r="20" 
        fill="none" 
        strokeWidth="4"
      />
      <circle 
        className="spinner-progress" 
        cx="25" 
        cy="25" 
        r="20" 
        fill="none" 
        strokeWidth="4"
        stroke="url(#spinner-gradient)"
      />
    </svg>
  </div>
);

const DotsSpinner = () => (
  <div className="spinner-dots">
    {[0, 1, 2].map((i) => (
      <motion.div
        key={i}
        className="spinner-dot"
        animate={{
          scale: [1, 1.5, 1],
          opacity: [0.5, 1, 0.5],
        }}
        transition={{
          duration: 0.8,
          repeat: Infinity,
          delay: i * 0.15,
        }}
      />
    ))}
  </div>
);

const PulseSpinner = () => (
  <div className="spinner-pulse">
    <motion.div
      className="pulse-ring"
      animate={{
        scale: [1, 2],
        opacity: [1, 0],
      }}
      transition={{
        duration: 1.5,
        repeat: Infinity,
        ease: 'easeOut',
      }}
    />
    <motion.div
      className="pulse-ring"
      animate={{
        scale: [1, 2],
        opacity: [1, 0],
      }}
      transition={{
        duration: 1.5,
        repeat: Infinity,
        ease: 'easeOut',
        delay: 0.5,
      }}
    />
    <div className="pulse-center" />
  </div>
);

const ScanSpinner = () => (
  <div className="spinner-scan">
    <div className="scan-document">
      <motion.div
        className="scan-line"
        animate={{
          y: ['0%', '100%', '0%'],
        }}
        transition={{
          duration: 2,
          repeat: Infinity,
          ease: 'easeInOut',
        }}
      />
    </div>
  </div>
);

const AISpinner = () => (
  <div className="spinner-ai">
    <motion.div
      className="ai-brain"
      animate={{
        rotate: [0, 360],
      }}
      transition={{
        duration: 3,
        repeat: Infinity,
        ease: 'linear',
      }}
    >
      {[...Array(8)].map((_, i) => (
        <motion.div
          key={i}
          className="ai-node"
          style={{
            transform: `rotate(${i * 45}deg) translateY(-20px)`,
          }}
          animate={{
            scale: [1, 1.3, 1],
            opacity: [0.5, 1, 0.5],
          }}
          transition={{
            duration: 1,
            repeat: Infinity,
            delay: i * 0.1,
          }}
        />
      ))}
    </motion.div>
    <div className="ai-center">
      <svg viewBox="0 0 24 24" fill="none">
        <path 
          d="M12 2L2 7L12 12L22 7L12 2Z" 
          stroke="currentColor" 
          strokeWidth="2" 
          strokeLinecap="round" 
          strokeLinejoin="round"
        />
        <path 
          d="M2 17L12 22L22 17" 
          stroke="currentColor" 
          strokeWidth="2" 
          strokeLinecap="round" 
          strokeLinejoin="round"
        />
        <path 
          d="M2 12L12 17L22 12" 
          stroke="currentColor" 
          strokeWidth="2" 
          strokeLinecap="round" 
          strokeLinejoin="round"
        />
      </svg>
    </div>
  </div>
);

export const Skeleton = ({ 
  width, 
  height, 
  variant = 'rect',
  className = '' 
}) => (
  <div 
    className={`skeleton skeleton--${variant} ${className}`}
    style={{ width, height }}
  />
);

export const SkeletonText = ({ lines = 3, className = '' }) => (
  <div className={`skeleton-text ${className}`}>
    {[...Array(lines)].map((_, i) => (
      <Skeleton 
        key={i} 
        height="16px" 
        width={i === lines - 1 ? '60%' : '100%'} 
      />
    ))}
  </div>
);

export default LoadingSpinner;
