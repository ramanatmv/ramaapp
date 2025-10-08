from flask import Flask, request, render_template_string, jsonify, redirect, url_for
import logging
import threading
import time
from datetime import datetime, timedelta
import json
import os
from multi_agent_runner import run_agent_workflow, run_scheduler, cleanup_expired_sessions, get_session_statistics
from validation_rules import form_validator  # Phase 1 addition

app = Flask(__name__)

def get_current_and_future_hours():
    """Generate hours for dropdowns in AM/PM format."""
    now = datetime.now()
    today_hours = []
    for hour in range(now.hour, 24):
        time_val = f"{hour:02d}:00"
        dt = datetime.strptime(time_val, "%H:%M")
        display_text = f"{dt.strftime('%-I:%M %p')}"
        today_hours.append((time_val, display_text))

    tomorrow_hours = []
    for hour in range(0, 24):
        time_val = f"{hour:02d}:00"
        dt = datetime.strptime(time_val, "%H:%M")
        display_text = f"{dt.strftime('%-I:%M %p')}"
        tomorrow_hours.append((time_val, display_text))
        
    return today_hours, tomorrow_hours

# Keep the FULL MODERN_MOBILE_TEMPLATE from mobile_ui_modern_oct3.py
MODERN_MOBILE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="mobile-web-app-capable" content="yes">
    <title>v<span class="brand-highlight">I</span>taApp - Your v<span class="brand-highlight">I</span>ta Coach</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        :root {
            --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            --success-gradient: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            --warning-gradient: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            --vita-gradient: linear-gradient(135deg, #667eea 0%, #f093fb 50%, #f5576c 100%);
            --card-shadow: 0 10px 30px rgba(0,0,0,0.1);
            --border-radius: 20px;
            --transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        .brand-highlight {
            background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            animation: vitaPulse 2s ease-in-out infinite alternate;
        }
        
        .vita-person {
            font-size: 0.95em;
            animation: personPulse 3s ease-in-out infinite;
            display: inline-block;
            text-shadow: 0 0 10px rgba(240, 147, 251, 0.6);
            vertical-align: baseline;
            line-height: 1;
        }
        
        @keyframes personPulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.1); }
        }        @keyframes vitaPulse {
            from { 
                transform: scale(1);
                filter: drop-shadow(0 0 5px rgba(240, 147, 251, 0.5));
            }
            to { 
                transform: scale(1.1);
                filter: drop-shadow(0 0 15px rgba(240, 147, 251, 0.8));
            }
        }
        
        .vita-brand {
            font-weight: 700;
            background: var(--vita-gradient);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            display: inline-block;
        }
        
        .vita-brand .brand-highlight {
            font-size: 1.3em;
            font-weight: 900;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            -webkit-tap-highlight-color: transparent;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 30%, #f093fb 60%, #f5576c 100%);
            background-size: 400% 400%;
            animation: gradientShift 15s ease infinite;
            min-height: 100vh;
            color: #2d3748;
            line-height: 1.6;
            position: relative;
            overflow-x: hidden;
        }
        
        body::before {
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: 
                radial-gradient(circle at 20% 50%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
                radial-gradient(circle at 80% 20%, rgba(255, 255, 255, 0.2) 0%, transparent 50%),
                radial-gradient(circle at 40% 80%, rgba(17, 153, 142, 0.2) 0%, transparent 50%),
                url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.05'%3E%3Cpath d='M30 30c0-6.627-5.373-12-12-12s-12 5.373-12 12 5.373 12 12 12 12-5.373 12-12zm12 0c0-6.627-5.373-12-12-12s-12 5.373-12 12 5.373 12 12 12 12-5.373 12-12z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
            animation: float 20s infinite linear;
            pointer-events: none;
            z-index: 0;
        }
        
        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        
        @keyframes float {
            0% { transform: translateX(-100px) translateY(-100px) rotate(0deg); }
            100% { transform: translateX(-100px) translateY(-100px) rotate(360deg); }
        }
        
        .app-container {
            max-width: 100%;
            margin: 0 auto;
            background: rgba(247, 250, 252, 0.95);
            backdrop-filter: blur(20px);
            min-height: 100vh;
            position: relative;
            z-index: 1;
            box-shadow: 0 0 50px rgba(0,0,0,0.1);
        }
        
        .header {
            background: linear-gradient(135deg, rgba(102, 126, 234, 0.95) 0%, rgba(118, 75, 162, 0.95) 50%, rgba(245, 87, 108, 0.95) 100%);
            backdrop-filter: blur(20px);
            color: white;
            padding: 40px 20px 50px;
            text-align: center;
            position: relative;
            overflow: hidden;
            border-bottom: 1px solid rgba(255,255,255,0.2);
        }
        
        .header::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: url("data:image/svg+xml,%3Csvg width='80' height='80' viewBox='0 0 80 80' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.1'%3E%3Ccircle cx='40' cy='40' r='3'/%3E%3Ccircle cx='20' cy='20' r='2'/%3E%3Ccircle cx='60' cy='20' r='2'/%3E%3Ccircle cx='20' cy='60' r='2'/%3E%3Ccircle cx='60' cy='60' r='2'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E") repeat;
            animation: sparkle 25s infinite linear;
            pointer-events: none;
        }
        
        @keyframes sparkle {
            0% { transform: translate(-50%, -50%) rotate(0deg); }
            100% { transform: translate(-50%, -50%) rotate(360deg); }
        }
        
        .header-content {
            position: relative;
            z-index: 2;
        }
        
        .app-icon {
            width: 100px;
            height: 100px;
            background: linear-gradient(135deg, rgba(255,255,255,0.3) 0%, rgba(240, 147, 251, 0.2) 100%);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 20px;
            backdrop-filter: blur(10px);
            border: 3px solid rgba(255,255,255,0.4);
            position: relative;
            overflow: hidden;
        }
        
        .app-icon::before {
            content: 'v';
            position: absolute;
            left: 20px;
            font-size: 32px;
            font-weight: 700;
            color: white;
        }
        
        .app-icon::after {
            content: 'ta';
            position: absolute;
            right: 20px;
            font-size: 32px;
            font-weight: 700;
            color: white;
        }
        
        .app-icon i {
            font-size: 42px;
            color: #f093fb;
            z-index: 2;
            text-shadow: 0 0 20px rgba(240, 147, 251, 0.8);
            animation: iconPulse 3s ease-in-out infinite;
        }
        
        .vita-letters {
            position: absolute;
            bottom: -8px;
            right: -8px;
            display: flex;
            font-size: 8px;
            font-weight: 700;
            z-index: 4;
        }
        
        .vita-letters span {
            animation: vitaPulse 2s ease-in-out infinite alternate;
        }
        
        .vita-v {
            color: var(--primary-color);
        }
        
        .vita-i {
            color: var(--secondary-color);
            font-size: 10px;
            margin: 0 1px;
        }
        
        .vita-ta {
            color: var(--primary-color);
        }
        
        /* Plan Integration Styles */
        .integration-options {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        
        .integration-option {
            display: flex;
            align-items: center;
            padding: 12px;
            border: 2px solid rgba(103, 126, 234, 0.2);
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s ease;
            background: rgba(255, 255, 255, 0.5);
        }
        
        .integration-option:hover {
            border-color: var(--primary-color);
            background: rgba(103, 126, 234, 0.05);
        }
        
        .integration-option input[type="radio"] {
            margin-right: 12px;
            transform: scale(1.2);
        }
        
        .integration-option input[type="radio"]:checked + .option-content {
            color: var(--primary-color);
        }
        
        .integration-option input[type="radio"]:checked + .option-content .option-icon {
            background: var(--vita-gradient);
            color: white;
        }
        
        .option-content {
            display: flex;
            align-items: center;
            gap: 12px;
            flex: 1;
        }
        
        .option-icon {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(103, 126, 234, 0.1);
            transition: all 0.3s ease;
        }
        
        .option-text strong {
            display: block;
            font-weight: 600;
            margin-bottom: 2px;
        }
        
        .option-text small {
            color: #6b7280;
            font-size: 12px;
        }
        
        @keyframes iconPulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.1); }
        }
        
        .app-title {
            font-size: 32px;
            font-weight: 700;
            margin-bottom: 8px;
            text-shadow: 0 2px 10px rgba(0,0,0,0.2);
        }
        
        .app-subtitle {
            font-size: 16px;
            opacity: 0.9;
            font-weight: 400;
            margin-bottom: 16px;
        }
        
        .inspirational-quote {
            font-size: 15px;
            font-style: italic;
            opacity: 0.95;
            background: rgba(255,255,255,0.15);
            padding: 12px 20px;
            border-radius: 25px;
            border: 1px solid rgba(255,255,255,0.2);
            backdrop-filter: blur(10px);
            max-width: 350px;
            margin: 0 auto;
            animation: glow 3s ease-in-out infinite alternate;
        }
        
        @keyframes glow {
            from { box-shadow: 0 0 10px rgba(255,255,255,0.3); }
            to { box-shadow: 0 0 20px rgba(255,255,255,0.5); }
        }
        
        .main-content {
            padding: 30px 20px;
            transform: translateY(-20px);
            position: relative;
            z-index: 1;
        }
        
        .floating-icons {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: -1;
        }
        
        .floating-icon {
            position: absolute;
            font-size: 24px;
            opacity: 0.6;
            animation: floatUp 12s infinite linear;
        }
        
        .floating-icon:nth-child(1) { left: 10%; }
        .floating-icon:nth-child(2) { left: 20%; }
        .floating-icon:nth-child(3) { left: 30%; }
        .floating-icon:nth-child(4) { left: 70%; }
        .floating-icon:nth-child(5) { left: 80%; }
        .floating-icon:nth-child(6) { left: 90%; }
        
        @keyframes floatUp {
            0% {
                transform: translateY(100vh) rotate(0deg);
                opacity: 0;
            }
            10% {
                opacity: 0.6;
            }
            90% {
                opacity: 0.6;
            }
            100% {
                transform: translateY(-100px) rotate(360deg);
                opacity: 0;
            }
        }

        /* vIta floating elements */
        .vita-float {
            position: fixed;
            font-size: 14px;
            font-weight: 600;
            opacity: 0.1;
            pointer-events: none;
            z-index: 1;
            color: var(--secondary-color);
            animation: vitaFloat 15s infinite linear;
        }
        
        .vita-float.highlight {
            background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            opacity: 0.15;
        }
        
        @keyframes vitaFloat {
            0% { transform: translateY(100vh) rotate(0deg); }
            100% { transform: translateY(-100px) rotate(360deg); }
        }
        
        .vita-float:nth-child(7) { left: 10%; animation-delay: 1s; }
        .vita-float:nth-child(8) { left: 25%; animation-delay: 3s; }
        .vita-float:nth-child(9) { left: 15%; animation-delay: 5s; }
        .vita-float:nth-child(10) { left: 45%; animation-delay: 7s; }
        .vita-float:nth-child(11) { left: 35%; animation-delay: 9s; }
        .vita-float:nth-child(12) { left: 65%; animation-delay: 11s; }
        .vita-float:nth-child(13) { left: 55%; animation-delay: 13s; }
        .vita-float:nth-child(14) { left: 85%; animation-delay: 15s; }
        
        .wellness-card {
            background: white;
            border-radius: var(--border-radius);
            box-shadow: var(--card-shadow);
            margin-bottom: 24px;
            overflow: hidden;
            border: 1px solid rgba(255,255,255,0.8);
            transition: var(--transition);
        }
        
        .wellness-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 20px 40px rgba(0,0,0,0.15);
        }
        
        .card-header {
            padding: 24px;
            background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
            border-bottom: 1px solid #e2e8f0;
            cursor: pointer;
            transition: var(--transition);
        }
        
        .card-header:hover {
            background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%);
        }
        
        .card-title {
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        
        .title-content {
            display: flex;
            align-items: center;
            gap: 16px;
        }
        
        .title-icon {
            width: 48px;
            height: 48px;
            background: var(--vita-gradient);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 20px;
            position: relative;
            overflow: hidden;
        }
        
        .title-icon::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: url("data:image/svg+xml,%3Csvg width='20' height='20' viewBox='0 0 20 20' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='%23ffffff' fill-opacity='0.1'%3E%3Ccircle cx='10' cy='10' r='2'/%3E%3C/g%3E%3C/svg%3E") repeat;
            animation: sparkle 10s infinite linear;
        }
        
        .title-icon i {
            z-index: 2;
        }
        
        .title-text h3 {
            font-size: 20px;
            font-weight: 700;
            color: #1a202c;
            margin-bottom: 4px;
        }
        
        .title-text p {
            font-size: 14px;
            color: #718096;
            margin: 0;
        }
        
        .expand-icon {
            width: 40px;
            height: 40px;
            background: #f7fafc;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: var(--transition);
            color: #718096;
        }
        
        .expand-icon.expanded {
            background: var(--primary-gradient);
            color: white;
            transform: rotate(180deg);
        }
        
        .card-content {
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.4s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        .card-content.expanded {
            max-height: 2000px;
        }
        
        .card-body {
            padding: 32px 24px;
        }
        
        .form-grid {
            display: grid;
            gap: 24px;
        }
        
        .form-row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 16px;
        }
        
        .input-group {
            position: relative;
        }
        
        .input-label {
            display: block;
            font-weight: 600;
            font-size: 14px;
            color: #4a5568;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .input-label i {
            color: #667eea;
            font-size: 16px;
        }
        
        .modern-input {
            width: 100%;
            padding: 16px 20px;
            border: 2px solid #e2e8f0;
            border-radius: 16px;
            font-size: 16px;
            font-family: inherit;
            background: #fafbfc;
            transition: var(--transition);
            -webkit-appearance: none;
        }
        
        .modern-input:focus {
            outline: none;
            border-color: #667eea;
            background: white;
            box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
            transform: translateY(-2px);
        }
        
        .modern-select {
            background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b7280' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='m6 8 4 4 4-4'/%3e%3c/svg%3e");
            background-position: right 16px center;
            background-repeat: no-repeat;
            background-size: 16px;
            padding-right: 48px;
        }
        
        .action-button {
            background: var(--primary-gradient);
            color: white;
            border: none;
            border-radius: 16px;
            padding: 18px 32px;
            font-size: 18px;
            font-weight: 700;
            width: 100%;
            cursor: pointer;
            transition: var(--transition);
            box-shadow: 0 8px 20px rgba(102, 126, 234, 0.3);
            position: relative;
            overflow: hidden;
        }
        
        .action-button::before {
            content: '';
            position: absolute;
            top: 0;
            left: -100%;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent);
            transition: left 0.5s;
        }
        
        .action-button:hover::before {
            left: 100%;
        }
        
        .action-button:hover {
            transform: translateY(-3px);
            box-shadow: 0 12px 30px rgba(102, 126, 234, 0.4);
        }
        
        .action-button:active {
            transform: translateY(-1px);
        }
        
        .action-button:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            pointer-events: none;
        }
        
        .action-button.completed {
            background: #4CAF50 !important;
            color: white;
        }
        
        .success-button {
            background: var(--success-gradient);
            box-shadow: 0 8px 20px rgba(17, 153, 142, 0.3);
        }
        
        .success-button:hover {
            box-shadow: 0 12px 30px rgba(17, 153, 142, 0.4);
        }
        
        .feature-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 16px;
            margin-top: 24px;
        }
        
        .feature-item {
            background: #f8fafc;
            border-radius: 16px;
            padding: 20px;
            text-align: center;
            border: 2px solid transparent;
            transition: var(--transition);
            cursor: pointer;
        }
        
        .feature-item:hover {
            border-color: #667eea;
            background: white;
            transform: translateY(-2px);
        }
        
        .feature-item.selected {
            background: var(--primary-gradient);
            color: white;
        }
        
        .feature-icon {
            font-size: 32px;
            margin-bottom: 12px;
            display: block;
        }
        
        .feature-name {
            font-weight: 600;
            font-size: 14px;
        }
        
        .hidden {
            display: none !important;
        }
        
        .loading {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
            color: #718096;
        }
        
        .spinner {
            width: 20px;
            height: 20px;
            border: 2px solid #e2e8f0;
            border-top: 2px solid #667eea;
            border-radius: 50%;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .vita-options {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 16px;
        }
        
        .vita-toggle {
            background: #f8fafc;
            border: 2px solid #e2e8f0;
            border-radius: 16px;
            padding: 20px;
            text-align: center;
            cursor: pointer;
            transition: var(--transition);
            position: relative;
        }
        
        .vita-toggle.active {
            background: var(--primary-gradient);
            color: white;
            border-color: transparent;
            transform: scale(1.05);
        }
        
        .check-icon {
            position: absolute;
            top: 8px;
            right: 8px;
            background: rgba(255, 255, 255, 0.9);
            color: #22c55e;
            border-radius: 50%;
            width: 24px;
            height: 24px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 12px;
            font-weight: bold;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
            transition: var(--transition);
        }
        
        .vita-toggle:not(.active) .check-icon {
            opacity: 0;
            transform: scale(0.8);
        }
        
        .vita-toggle input {
            position: absolute;
            opacity: 0;
            pointer-events: none;
        }
        
        .vita-wisdom {
            background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
            border: 2px solid #f59e0b;
            border-radius: 16px;
            padding: 16px 20px;
            margin-top: 24px;
            text-align: center;
            font-size: 14px;
            color: #92400e;
            font-style: italic;
            line-height: 1.5;
            box-shadow: 0 4px 12px rgba(245, 158, 11, 0.2);
        }
        
        .toggle-icon {
            font-size: 28px;
            margin-bottom: 8px;
            display: block;
        }
        
        .toggle-label {
            font-weight: 600;
            font-size: 14px;
        }
        
        @media (max-width: 480px) {
            .form-row {
                grid-template-columns: 1fr;
            }
            
            .feature-grid, .vita-options {
                grid-template-columns: repeat(2, 1fr);
            }
        }
    </style>
</head>
<body>


    <!-- ERROR MESSAGE DISPLAY - INSERT THIS SECTION -->
    {% if error %}
    <div style="background: linear-gradient(135deg, #ff6b6b, #ee5a6f); 
                color: white; 
                padding: 20px; 
                margin: 20px auto; 
                border-radius: 15px; 
                box-shadow: 0 4px 12px rgba(255,107,107,0.3); 
                position: fixed; 
                top: 20px; 
                left: 50%; 
                transform: translateX(-50%); 
                z-index: 99999; 
                max-width: 90%; 
                width: 400px;
                animation: slideDown 0.3s ease-out;">
        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px;">
            <i class="fas fa-exclamation-triangle" style="font-size: 24px;"></i>
            <h3 style="margin: 0; font-size: 18px;">Validation Error</h3>
        </div>
        <div style="white-space: pre-line; font-size: 14px; line-height: 1.6;">
            {{ error }}
        </div>
        <button onclick="this.parentElement.style.display='none'" 
                style="margin-top: 15px; 
                       padding: 8px 16px; 
                       background: rgba(255,255,255,0.2); 
                       border: 1px solid rgba(255,255,255,0.4); 
                       border-radius: 8px; 
                       color: white; 
                       cursor: pointer; 
                       border: none;
                       font-size: 14px;
                       font-weight: 600;">
            Dismiss
        </button>
    </div>
    
    <style>
        @keyframes slideDown {
            from {
                opacity: 0;
                transform: translateX(-50%) translateY(-20px);
            }
            to {
                opacity: 1;
                transform: translateX(-50%) translateY(0);
            }
        }
    </style>
    {% endif %}
    <!-- END ERROR MESSAGE DISPLAY -->

    <div class="app-container">
        <header class="header">
            <div class="header-content">
                <!-- Rest of your existing template continues here -->
    <div class="app-container">
        <header class="header">
            <div class="header-content">
                <div class="app-icon">
                    <i class="fas fa-heart-pulse"></i>
                    <div class="vita-letters">
                        <span class="vita-v">v</span>
                        <span class="vita-i">I</span>
                        <span class="vita-ta">ta</span>
                    </div>
                </div>
                <h1 class="app-title">V<span class="vita-person">🧍‍♂️</span>TA<span class="vita-person">🧍‍♀️</span>nspire</h1>
                <p class="app-subtitle">Where Vitality Meets Inspiration</p>
                <div class="inspirational-quote">
                    "Transform your life, one step at a time. Your V<span class="vita-person">🧍‍♂️</span>TA journey starts here! 🌟"
                </div>
            </div>
        </header>
        
        <main class="main-content">
            <!-- Floating Wellness Icons for Inspiration -->
            <div class="floating-icons">
                <div class="floating-icon" style="animation-delay: 0s;">💪</div>
                <div class="floating-icon" style="animation-delay: 2s;">🏃‍♀️</div>
                <div class="floating-icon" style="animation-delay: 4s;">🧘‍♂️</div>
                <div class="floating-icon" style="animation-delay: 6s;">🥗</div>
                <div class="floating-icon" style="animation-delay: 8s;">❤️</div>
                <div class="floating-icon" style="animation-delay: 10s;">⭐</div>
                
                <!-- VITa branded floating text -->
                <div class="vita-float highlight">V<span style="color: var(--primary-color);">🧍‍♀️</span>TA</div>
                <div class="vita-float">wellness</div>
                <div class="vita-float highlight">V<span style="color: var(--primary-color);">🧍‍♂️</span>TAl</div>
                <div class="vita-float">energy</div>
                <div class="vita-float highlight">V<span style="color: var(--primary-color);">🧍‍♀️</span>be</div>
                <div class="vita-float">health</div>
                <div class="vita-float highlight">V<span style="color: var(--primary-color);">🧍‍♂️</span>TAlity</div>
                <div class="vita-float">strength</div>
                <div class="floating-icon" style="animation-delay: 8s;">❤️</div>
                <div class="floating-icon" style="animation-delay: 10s;">⭐</div>
            </div>
            
            <form method="post" id="wellness-form">
                <input type="hidden" name="mobile_view" value="true">
                
                <!-- User Type Selection -->
                <div class="wellness-card">
                    <div class="card-header" onclick="toggleCard('user-type')">
                        <div class="card-title">
                            <div class="title-content">
                                <div class="title-icon">
                                    <i class="fas fa-user-circle"></i>
                                </div>
                                <div class="title-text">
                                    <h3>Getting Started</h3>
                                    <p>Tell us about yourself with V<span class="vita-person">🧍‍♀️</span>TA</p>
                                </div>
                            </div>
                            <div class="expand-icon expanded" id="user-type-toggle">
                                <i class="fas fa-chevron-down"></i>
                            </div>
                        </div>
                    </div>
                    <div class="card-content expanded" id="user-type-content">
                        <div class="card-body">
                            <div class="input-group">
                                <label class="input-label">
                                    <i class="fas fa-users"></i>
                                    Are you new or returning?
                                </label>
                                <select name="user_type" id="user_type" class="modern-input modern-select" onchange="handleUserTypeChange()" required>
                                    <option value="">Choose your status...</option>
                                    <option value="new">🆕 New User - Create my first V<span class="vita-person">🧍‍♀️</span>TA plan</option>
                                    <option value="existing">👤 Returning User - Access my saved plans</option>
                                </select>
                            </div>
                            
                            <!-- New User Fields -->
                            <div id="new-user-fields" class="hidden">
                                <div class="form-grid">
                                    <div class="input-group">
                                        <label class="input-label">
                                            <i class="fas fa-envelope"></i>
                                            Email Address
                                        </label>
                                        <input type="email" name="new_user_email" class="modern-input" placeholder="your@email.com" required>
                                    </div>
                                    
                                    <div class="input-group">
                                        <label class="input-label" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
                                            <input type="checkbox" name="send_plan_email" value="yes" checked style="margin: 0;">
                                            <i class="fas fa-paper-plane"></i>
                                            Send me a copy of my plan via email
                                        </label>
                                    </div>
                                    
                                    <div class="input-group">
                                        <label class="input-label">
                                            <i class="fab fa-whatsapp"></i>
                                            Enter WhatsApp number for notifications (optional)
                                        </label>
                                        <input type="tel" name="phone_number" class="modern-input" placeholder="+1 (555) 123-4567">
                                    </div>
                                </div>
                            </div>
                            
                            <!-- Existing User Fields -->
                            <div id="existing-user-fields" class="hidden">
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-envelope"></i>
                                        Enter Your Email Address to Access Saved Plans
                                    </label>
                                    <input type="email" name="existing_plan_id" class="modern-input" placeholder="your@email.com">
                                    <small style="color: #6b7280; font-size: 13px; margin-top: 8px; display: block;">
                                        We'll look up your saved VITA plans using this email address
                                    </small>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Wellness Profile -->
                <div class="wellness-card" id="profile-card">
                    <div class="card-header" onclick="toggleCard('profile')">
                        <div class="card-title">
                            <div class="title-content">
                                <div class="title-icon">
                                    <i class="fas fa-user-heart"></i>
                                </div>
                                                                <div class="title-text">
                                    <h3>Your V<span class="vita-person">🧍‍♂️</span>TA Profile</h3>
                                    <p>Help us personalize your experience</p>
                                </div>
                            </div>
                            <div class="expand-icon expanded" id="profile-toggle">
                                <i class="fas fa-chevron-down"></i>
                            </div>
                        </div>
                    </div>
                    <div class="card-content expanded" id="profile-content">
                        <div class="card-body">
                            <div class="form-grid">
                                <!-- Avatar Selection -->
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-user-astronaut"></i>
                                        Choose Your V<span class="vita-person">🧍‍♂️</span>TA Avatar
                                    </label>
                                    <select name="vita_avatar" class="modern-input modern-select" onchange="handleAvatarChange()" required>
                                        <option value="">Select your avatar...</option>
                                        <option value="Alex">🏃‍♂️ Alex - The Energetic Runner</option>
                                        <option value="Maya">🧘‍♀️ Maya - The Mindful Athlete</option>
                                        <option value="Jordan">💪 Jordan - The Strength Coach</option>
                                        <option value="Sam">🌟 Sam - The Wellness Guide</option>
                                        <option value="Riley">🏃‍♀️ Riley - The Marathon Master</option>
                                        <option value="custom">✨ Create My Own Avatar</option>
                                    </select>
                                </div>
                                
                                <!-- Custom Avatar Name -->
                                <div class="input-group hidden" id="custom-avatar-group">
                                    <label class="input-label">
                                        <i class="fas fa-magic"></i>
                                        Name Your Personal v<span class="brand-highlight">I</span>ta Avatar
                                    </label>
                                    <input type="text" name="custom_avatar_name" class="modern-input" 
                                           placeholder="e.g., Coach Phoenix, Wellness Warrior, etc.">
                                </div>
                                
                                <!-- Avatar Description -->
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-comment-dots"></i>
                                        Describe Your Avatar's Personality
                                    </label>
                                    <textarea name="vita_description" class="modern-input" rows="3" 
                                              placeholder="e.g., Motivational, supportive, and always pushing for the best results..."></textarea>
                                </div>
                                
                                <div class="form-row">
                                    <div class="input-group">
                                        <label class="input-label">
                                            <i class="fas fa-birthday-cake"></i>
                                            Age
                                        </label>
                                        <select name="age" class="modern-input modern-select" required>
                                            <option value="">Select age...</option>
                                            {% for age in range(15, 76) %}
                                            <option value="{{age}}">{{age}} years old</option>
                                            {% endfor %}
                                        </select>
                                    </div>
                                    <div class="input-group">
                                        <label class="input-label">
                                            <i class="fas fa-venus-mars"></i>
                                            Gender
                                        </label>
                                        <select name="gender" class="modern-input modern-select" required>
                                            <option value="">Select...</option>
                                            <option value="male">Male</option>
                                            <option value="female">Female</option>
                                            <option value="other">Other</option>
                                        </select>
                                    </div>
                                </div>
                                
                                <div class="form-row">
                                    <div class="input-group">
                                        <label class="input-label">
                                            <i class="fas fa-ruler-vertical"></i>
                                            Height (ft)
                                        </label>
                                        <select name="height_feet" class="modern-input modern-select" required>
                                            <option value="">Feet</option>
                                            <option value="4">4 ft</option>
                                            <option value="5">5 ft</option>
                                            <option value="6">6 ft</option>
                                            <option value="7">7 ft</option>
                                        </select>
                                    </div>
                                    <div class="input-group">
                                        <label class="input-label">
                                            <i class="fas fa-ruler"></i>
                                            Height (in)
                                        </label>
                                        <select name="height_inches" class="modern-input modern-select" required>
                                            <option value="">Inches</option>
                                            {% for i in range(12) %}
                                            <option value="{{i}}">{{i}} in</option>
                                            {% endfor %}
                                        </select>
                                    </div>
                                </div>
                                
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-weight"></i>
                                        Weight (lbs)
                                    </label>
                                    <input type="number" name="weight" class="modern-input" placeholder="150" min="80" max="400" required>
                                </div>
                                
                                <!-- Health & Mobility -->
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-walking"></i>
                                        Mobility Restrictions or Injuries
                                    </label>
                                    <textarea name="mobility_restrictions" class="modern-input" rows="2" 
                                              placeholder="e.g., Previous knee injury, lower back issues, etc. (leave blank if none)"></textarea>
                                </div>
                                
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-heartbeat"></i>
                                        Health Conditions or Medications
                                    </label>
                                    <textarea name="health_conditions" class="modern-input" rows="2" 
                                              placeholder="e.g., Diabetes, blood pressure medication, etc. (leave blank if none)"></textarea>
                                </div>
                                
                                <!-- Nutrition & Dietary -->
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-utensils"></i>
                                        Dietary Restrictions or Preferences
                                    </label>
                                    <textarea name="dietary_restrictions" class="modern-input" rows="2" 
                                              placeholder="e.g., Vegetarian, gluten-free, food allergies, etc. (leave blank if none)"></textarea>
                                </div>
                                
                                <!-- Fitness Goals -->
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-target"></i>
                                        Fitness Goals
                                    </label>
                                    <textarea name="fitness_goals" class="modern-input" rows="2" 
                                              placeholder="e.g., Run a 5K, lose weight, build endurance, improve strength, etc."></textarea>
                                </div>
                                
                                <!-- Additional Details -->
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-info-circle"></i>
                                        Additional Details or Special Requests
                                    </label>
                                    <textarea name="other_details" class="modern-input" rows="3" 
                                              placeholder="Any other information you'd like to share about your wellness journey, preferences, or specific needs..."></textarea>
                                </div>
                                
                                <!-- Location -->
                                <div class="input-group" id="location-section" style="display: none;">
                                    <label class="input-label">
                                        <i class="fas fa-map-marker-alt"></i>
                                        Location (City, State)
                                    </label>
                                    <input type="text" name="location" class="modern-input" 
                                           placeholder="e.g., New York, NY">
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Premade Training Plans -->
                <div class="wellness-card">
                    <div class="card-header" onclick="toggleCard('premade-plans')">
                        <div class="card-title">
                            <div class="title-content">
                                <div class="title-icon">
                                    <i class="fas fa-clipboard-list"></i>
                                </div>
                                <div class="title-text">
                                    <h3>Pre-Made Training Plans</h3>
                                    <p>Choose from our structured training programs</p>
                                </div>
                            </div>
                            <div class="expand-icon expanded" id="premade-plans-toggle">
                                <i class="fas fa-chevron-down"></i>
                            </div>
                        </div>
                    </div>
                    <div class="card-content expanded" id="premade-plans-content">
                        <div class="card-body">
                            <div class="input-group">
                                <label class="input-label">
                                    <i class="fas fa-route"></i>
                                    Training Plan Category
                                </label>
                                <select id="run_plan" name="run_plan" class="modern-input modern-select" onchange="handleRunPlanChange()">
                                    <option value="">Select plan category...</option>
                                    <option value="daily_fitness">Daily Fitness</option>
                                    <option value="fitness_goal">Fitness Goal</option>
                                    <option value="athletic_goal">Athletic Goal</option>
                                </select>
                            </div>
                            
                            <div class="input-group" id="unified-plan-type-group" style="display:none;">
                                <label class="input-label">
                                    <i class="fas fa-target"></i>
                                    Specific Plan Type
                                </label>
                                <select id="unified_plan_type" name="unified_plan_type" class="modern-input modern-select" onchange="handleUnifiedPlanTypeChange()">
                                    <option value="">Select specific plan...</option>
                                    <option value="individual_daily" data-parent="daily_fitness">Individual Daily</option>
                                    <option value="group_daily" data-parent="daily_fitness">Group Daily</option>
                                    <option value="starting_fitness" data-parent="fitness_goal">Build Base Fitness</option>
                                    <option value="weight_loss_fitness" data-parent="fitness_goal">Weight Loss</option>
                                    <option value="endurance_fitness" data-parent="fitness_goal">Endurance Building</option>
                                    <option value="hm_300" data-parent="athletic_goal">Half Marathon 3:00</option>
                                    <option value="hm_230" data-parent="athletic_goal">Half Marathon 2:30</option>
                                    <option value="hm_200" data-parent="athletic_goal">Half Marathon 2:00</option>
                                    <option value="hm_130" data-parent="athletic_goal">Half Marathon 1:30</option>
                                    <option value="m_530" data-parent="athletic_goal">Marathon 5:30</option>
                                    <option value="m_500" data-parent="athletic_goal">Marathon 5:00</option>
                                    <option value="m_430" data-parent="athletic_goal">Marathon 4:30</option>
                                    <option value="m_400" data-parent="athletic_goal">Marathon 4:00</option>
                                </select>
                            </div>
                            
                            <div class="form-grid">
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-calendar-week"></i>
                                        Plan Duration (Number of Weeks)
                                    </label>
                                    <select id="plan_period_premade" name="plan_period_premade" class="modern-input modern-select">
                                        <option value="">Select duration...</option>
                                        <option value="2">2 weeks</option>
                                        <option value="4">4 weeks</option>
                                        <option value="6">6 weeks</option>
                                        <option value="8">8 weeks</option>
                                        <option value="10">10 weeks</option>
                                        <option value="12">12 weeks</option>
                                        <option value="14">14 weeks</option>
                                        <option value="16">16 weeks</option>
                                        <option value="18">18 weeks</option>
                                        <option value="20">20 weeks</option>
                                    </select>
                                </div>
                                
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-eye"></i>
                                        Display Option
                                    </label>
                                    <select id="plan_display" name="plan_display" class="modern-input modern-select">
                                        <option value="full_plan">Full Plan</option>
                                        <option value="one_day">1 Day</option>
                                        <option value="this_week">This Week</option>
                                    </select>
                                </div>
                            </div>
                            
                            <div class="info-box" style="margin-top: 16px; padding: 12px; background: rgba(103, 126, 234, 0.1); border-radius: 8px; border-left: 4px solid var(--primary-color);">
                                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
                                    <i class="fas fa-info-circle" style="color: var(--primary-color);"></i>
                                    <strong style="color: var(--primary-color);">About Pre-Made Plans</strong>
                                </div>
                                <p style="margin: 0; font-size: 13px; color: #6b7280; line-height: 1.4;">
                                    These are structured training programs designed for specific goals. Choose from daily fitness routines, fitness building programs, or athletic performance plans with specific time targets. Select your desired plan duration to generate a complete multi-week program.
                                </p>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Wellness Goals -->
                <div class="wellness-card">
                    <div class="card-header" onclick="toggleCard('goals')">
                        <div class="card-title">
                            <div class="title-content">
                                <div class="title-icon">
                                    <i class="fas fa-bullseye"></i>
                                </div>
                                <div class="title-text">
                                    <h3>V<span class="vita-person">🧍‍♀️</span>TA Goals</h3>
                                    <p>What would you like to vitalize?</p>
                                </div>
                            </div>
                            <div class="expand-icon expanded" id="goals-toggle">
                                <i class="fas fa-chevron-down"></i>
                            </div>
                        </div>
                    </div>
                    <div class="card-content expanded" id="goals-content">
                        <div class="card-body">
                            <div class="vita-options">
                                <div class="vita-toggle active" onclick="toggleVita('running', this)">
                                    <input type="checkbox" name="running_plan" value="yes" checked>
                                    <i class="fas fa-running toggle-icon"></i>
                                    <div class="toggle-label">Running Plan</div>
                                    <div class="check-icon"><i class="fas fa-check"></i></div>
                                </div>
                                
                                <div class="vita-toggle active" onclick="toggleVita('nutrition', this)">
                                    <input type="checkbox" name="show_nutrition" value="yes" checked>
                                    <i class="fas fa-apple-alt toggle-icon"></i>
                                    <div class="toggle-label">Nutrition</div>
                                    <div class="check-icon"><i class="fas fa-check"></i></div>
                                </div>
                                
                                <div class="vita-toggle active" onclick="toggleVita('strength', this)">
                                    <input type="checkbox" name="strength_training" value="yes" checked>
                                    <i class="fas fa-dumbbell toggle-icon"></i>
                                    <div class="toggle-label">Strength</div>
                                    <div class="check-icon"><i class="fas fa-check"></i></div>
                                </div>
                                
                                <div class="vita-toggle active" onclick="toggleVita('mindfulness', this)">
                                    <input type="checkbox" name="mindfulness_plan" value="yes" checked>
                                    <i class="fas fa-spa toggle-icon"></i>
                                    <div class="toggle-label">Mindfulness</div>
                                    <div class="check-icon"><i class="fas fa-check"></i></div>
                                </div>
                            </div>
                            
                            <!-- Plan Integration Option -->
                            <div style="margin: 24px 0; padding: 20px; background: linear-gradient(135deg, rgba(103, 126, 234, 0.1), rgba(118, 75, 162, 0.1)); border-radius: 16px; border: 1px solid rgba(103, 126, 234, 0.2);">
                                <h4 style="margin: 0 0 16px 0; color: var(--primary-color); font-weight: 600; display: flex; align-items: center; gap: 10px;">
                                    <i class="fas fa-puzzle-piece"></i>
                                    Plan Integration
                                </h4>
                                <div class="integration-options">
                                    <label class="integration-option" onclick="toggleIntegration('separate')">
                                        <input type="radio" name="plan_integration" value="separate">
                                        <div class="option-content">
                                            <div class="option-icon">
                                                <i class="fas fa-layer-group"></i>
                                            </div>
                                            <div class="option-text">
                                                <strong>Separate Plans</strong>
                                                <small>Each activity has its own detailed section</small>
                                            </div>
                                        </div>
                                    </label>
                                    
                                    <label class="integration-option" onclick="toggleIntegration('integrated')">
                                        <input type="radio" name="plan_integration" value="integrated">
                                        <div class="option-content">
                                            <div class="option-icon">
                                                <i class="fas fa-brain"></i>
                                            </div>
                                            <div class="option-text">
                                                <strong>Expert Integrated Plan</strong>
                                                <small>AI Coach combines all activities into daily routines</small>
                                            </div>
                                        </div>
                                    </label>
                                </div>
                                <div class="integration-description hidden" id="integrated-description">
                                    <div style="margin-top: 16px; padding: 12px; background: rgba(103, 126, 234, 0.05); border-radius: 8px; font-size: 13px; color: #6b7280;">
                                        <i class="fas fa-graduation-cap" style="color: var(--primary-color); margin-right: 8px;"></i>
                                        Our Expert Coach Agent will scientifically combine your selected activities into optimized daily routines based on athletic performance research and recovery principles.
                                    </div>
                                </div>
                            </div>
                            
                            <div class="form-grid">
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-calendar-day"></i>
                                        v<span class="brand-highlight">🏃‍♂️</span>ta Start Date
                                    </label>
                                    <input type="date" name="plan_start_date" class="modern-input" required>
                                </div>
                                </div>
                                
                                <!-- Current Fitness Level / Training History -->
                                <div class="input-group">
                                    <label class="input-label">
                                        <i class="fas fa-running"></i>
                                        Current Fitness Level / Training History
                                    </label>
                                    <textarea name="additional_details" class="modern-input" rows="3" 
                                              placeholder="Describe your current fitness level, running experience, training history, and any relevant background..."></textarea>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Action Buttons -->
                <div class="wellness-card">
                    <div class="card-body">
                        <button type="submit" name="action" value="get_forecast" class="action-button" id="generate-btn">
                            <i class="fas fa-magic" style="margin-right: 12px;"></i>
                            Generate My V<span class="vita-person">🧍‍♂️</span>TA Plan
                        </button>
                        
                        <button type="submit" name="action" value="confirm_plan" class="action-button success-button hidden" id="confirm-btn" style="margin-top: 16px;">
                            <i class="fas fa-check-circle" style="margin-right: 12px;"></i>
                            Confirm & Get My Plan
                        </button>
                        
                        <!-- Inspirational Note -->
                        <div class="vita-wisdom">
                            <i class="fas fa-lightbulb" style="margin-right: 8px; color: #fbbf24;"></i>
                            <em>"Your body is your best coach—listen to it and adjust for best v<span class="brand-highlight">I</span>ta experience"</em>
                        </div>
                    </div>
                </div>
            </form>
        </main>
    </div>
    
    <script>
        // Set today's date as default
        document.addEventListener('DOMContentLoaded', function() {
            const today = new Date().toISOString().split('T')[0];
            document.querySelector('[name="plan_start_date"]').value = today;
            
            // Initialize vita toggles
            document.querySelectorAll('.vita-toggle').forEach(toggle => {
                const checkbox = toggle.querySelector('input[type="checkbox"]');
                if (checkbox.checked) {
                    toggle.classList.add('active');
                }
            });
            
            // VITA person alternation
            const vitaPersons = document.querySelectorAll('.vita-person');
            vitaPersons.forEach((element, index) => {
                setInterval(() => {
                    const currentPerson = element.textContent;
                    element.textContent = currentPerson === '🧍‍♂️' ? '🧍‍♀️' : '🧍‍♂️';
                }, 4000 + (index * 800)); // Stagger the alternation
            });
        });
        
        function toggleCard(cardId) {
            const content = document.getElementById(cardId + '-content');
            const toggle = document.getElementById(cardId + '-toggle');
            
            content.classList.toggle('expanded');
            toggle.classList.toggle('expanded');
        }
        
        function handleAvatarChange() {
            const avatarSelect = document.querySelector('[name="vita_avatar"]');
            const customAvatarGroup = document.getElementById('custom-avatar-group');
            const customNameInput = document.querySelector('[name="custom_avatar_name"]');
            
            if (avatarSelect.value === 'custom') {
                customAvatarGroup.classList.remove('hidden');
                customNameInput.setAttribute('required', 'required');
            } else {
                customAvatarGroup.classList.add('hidden');
                customNameInput.removeAttribute('required');
                customNameInput.value = '';
            }
        }
        
        function handleUserTypeChange() {
            const userType = document.getElementById('user_type').value;
            const newUserFields = document.getElementById('new-user-fields');
            const existingUserFields = document.getElementById('existing-user-fields');
            const profileCard = document.getElementById('profile-card');
            const locationSection = document.getElementById('location-section');
            
            // Reset required attributes
            document.querySelectorAll('#new-user-fields input[required], #existing-user-fields input[required]').forEach(input => {
                input.removeAttribute('required');
            });
            
            if (userType === 'new') {
                newUserFields.classList.remove('hidden');
                existingUserFields.classList.add('hidden');
                profileCard.style.display = 'block';
                locationSection.style.display = 'block'; // Show location for new users
                
                // Make new user email required (location is now optional)
                document.querySelector('[name="new_user_email"]').setAttribute('required', 'required');
            } else if (userType === 'existing') {
                newUserFields.classList.add('hidden');
                existingUserFields.classList.remove('hidden');
                profileCard.style.display = 'none';
                locationSection.style.display = 'block'; // Show location for existing users
                
                // Make existing user email and location required
                document.querySelector('[name="existing_plan_id"]').setAttribute('required', 'required');
                document.querySelector('[name="location"]').setAttribute('required', 'required');
            }
        }
        
        function validateForm(event) {
            const userType = document.getElementById('user_type').value;
            
            // Only validate for new users
            if (userType !== 'new') {
                return true;
            }
            
            let errors = [];
            
            // Check all required fields for new users
            const requiredFields = {
                'user_type': 'User Type',
                'new_user_email': 'Email Address',
                'vita_avatar': 'VITA Avatar',
                'age': 'Age',
                'gender': 'Gender', 
                'height_feet': 'Height (Feet)',
                'height_inches': 'Height (Inches)',
                'weight': 'Weight',
                'plan_start_date': 'Plan Start Date'
            };
            
            // Check basic required fields
            for (const [fieldName, displayName] of Object.entries(requiredFields)) {
                const field = document.querySelector(`[name="${fieldName}"]`);
                if (!field || !field.value || field.value === '') {
                    errors.push(`${displayName} is required`);
                }
            }
            
            // Check if at least one wellness plan is selected
            const runPlan = document.querySelector('input[name="running_plan"]:checked');
            const nutrition = document.querySelector('input[name="show_nutrition"]:checked');
            const strength = document.querySelector('input[name="strength_training"]:checked');
            const mindfulness = document.querySelector('input[name="mindfulness_plan"]:checked');
            
            if (!runPlan && !nutrition && !strength && !mindfulness) {
                errors.push('At least one wellness plan must remain selected in the VITA Goals section');
            }
            
            // Check if plan integration option is selected
            const planIntegration = document.querySelector('input[name="plan_integration"]:checked');
            if (!planIntegration) {
                errors.push('Plan integration option is required (Separate Plans or Expert Integrated Plan)');
            }
            
            // Check if training plan fields are filled
            const runPlanSelect = document.getElementById('run_plan');
            const unifiedPlanType = document.getElementById('unified_plan_type');
            const planPeriod = document.getElementById('plan_period_premade');
            const planDisplay = document.getElementById('plan_display');
            
            if (!runPlanSelect.value) {
                errors.push('Training Plan Category is required');
            }
            
            if (!unifiedPlanType.value) {
                errors.push('Specific Plan Type is required');
            }
            
            if (!planPeriod.value) {
                errors.push('Plan Duration (Number of Weeks) is required');
            }
            
            if (!planDisplay.value) {
                errors.push('Display Option is required');
            }
            
            // If there are errors, prevent submission and show them
            if (errors.length > 0) {
                event.preventDefault();
                event.stopPropagation();
                
                const errorMessage = 'Please complete all required fields:\\n\\n' + errors.map(error => '• ' + error).join('\\n');
                alert(errorMessage);
                
                // Focus on the first empty required field
                for (const [fieldName] of Object.entries(requiredFields)) {
                    const field = document.querySelector(`[name="${fieldName}"]`);
                    if (field && (!field.value || field.value === '')) {
                        field.focus();
                        break;
                    }
                }
                
                return false;
            }
            
            return true;
        }
        
        function toggleVita(type, element) {
            const checkbox = element.querySelector('input[type="checkbox"]');
            checkbox.checked = !checkbox.checked;
            element.classList.toggle('active', checkbox.checked);
        }
        
        // Initialize vita toggle states on page load
        function initializeVitaToggles() {
            document.querySelectorAll('.vita-toggle').forEach(toggle => {
                const checkbox = toggle.querySelector('input[type="checkbox"]');
                if (checkbox) {
                    toggle.classList.toggle('active', checkbox.checked);
                }
            });
        }
        
        function toggleIntegration(type) {
            const description = document.getElementById('integrated-description');
            if (type === 'integrated') {
                description.classList.remove('hidden');
            } else {
                description.classList.add('hidden');
            }
        }
        
        function handleRunPlanChange() {
            const plan = document.getElementById('run_plan').value;
            const group = document.getElementById('unified-plan-type-group');
            const select = document.getElementById('unified_plan_type');
            const regularPlanPeriod = document.querySelector('[name="plan_period"]:not(#plan_period_premade)');
            const premadePlanPeriod = document.getElementById('plan_period_premade');
            const planDisplay = document.getElementById('plan_display');

            if (plan) {
                group.style.display = 'block';
                const options = select.querySelectorAll('option');

                options.forEach(opt => {
                    if (opt.value === '') {
                        opt.style.display = 'block';
                    } else {
                        opt.style.display = opt.getAttribute('data-parent') === plan ? 'block' : 'none';
                    }
                });
                select.value = '';
                premadePlanPeriod.value = ''; // Reset duration when plan category changes
            } else {
                group.style.display = 'none';
                select.value = '';
            }
        }
        
        function handleUnifiedPlanTypeChange() {
            const selectedPlan = document.getElementById('unified_plan_type').value;
            const planPeriod = document.getElementById('plan_period_premade');
            
            // Auto-set duration based on plan type
            if (selectedPlan.startsWith('hm_')) {
                // Half Marathon plans should be 16 weeks
                planPeriod.value = '16';
                console.log(`Auto-set plan duration to 16 weeks for Half Marathon plan: ${selectedPlan}`);
            } else if (selectedPlan.startsWith('m_')) {
                // Marathon plans should be 20 weeks  
                planPeriod.value = '20';
                console.log(`Auto-set plan duration to 20 weeks for Marathon plan: ${selectedPlan}`);
            } else if (selectedPlan.endsWith('_fitness')) {
                // Fitness plans default to 12 weeks
                planPeriod.value = '12';
                console.log(`Auto-set plan duration to 12 weeks for fitness plan: ${selectedPlan}`);
            } else if (selectedPlan.endsWith('_daily')) {
                // Daily plans default to 4 weeks
                planPeriod.value = '4';
                console.log(`Auto-set plan duration to 4 weeks for daily plan: ${selectedPlan}`);
            } else {
                // Reset to empty if no plan selected
                planPeriod.value = '';
            }
        }
        
        // Form submission handling
        document.getElementById('wellness-form').addEventListener('submit', function(e) {
            // Validate the form for new users
            const userType = document.getElementById('user_type').value;
            if (userType === 'new') {
                // Run validation - this will call preventDefault if validation fails
                const isValid = validateForm(e);
                if (!isValid) {
                    // Validation failed, form submission prevented
                    return false;
                }
            }
            
            // If we reach here, validation passed or user is existing user
            const submitBtn = e.submitter;
            const originalText = submitBtn.innerHTML;
            
            // Check if button is already disabled (prevent double submission)
            if (submitBtn.disabled) {
                e.preventDefault();
                return false;
            }
            
            // Check if this is a regenerate action
            const isRegenerate = submitBtn.name === 'regenerate_plan' || submitBtn.value === 'regenerate_plan';
            
            if (isRegenerate) {
                // Regenerate Plan clicked - refresh the page to reset form
                submitBtn.innerHTML = '<div class="loading"><div class="spinner"></div>Refreshing...</div>';
                submitBtn.disabled = true;
                
                // Clear any existing plans and refresh after a short delay
                setTimeout(() => {
                    window.location.href = window.location.pathname; // Refresh to clean state
                }, 1000);
                
                return; // Let the form submit to handle server-side regeneration
            }
            
            // Generate Plan clicked - disable immediately to prevent double submission
            submitBtn.innerHTML = '<div class="loading"><div class="spinner"></div>Generating...</div>';
            submitBtn.disabled = true;
            
            // Add visual feedback
            submitBtn.style.opacity = '0.8';
            submitBtn.style.cursor = 'not-allowed';
            
            // Add success message after a delay (assuming successful submission)
            setTimeout(() => {
                const planResults = document.querySelector('.plan-results, [style*="Training Plan"], [style*="Generated Plan"]');
                if (!planResults) {
                    // If no plan results visible yet, keep loading state
                    submitBtn.innerHTML = '<div class="loading"><div class="spinner"></div>Still generating...</div>';
                } else {
                    // Plan generated successfully
                    submitBtn.innerHTML = '✅ Plan Generated Successfully';
                    submitBtn.classList.add('completed');
                    submitBtn.style.background = '#4CAF50';
                }
            }, 5000);
            
            // Check more frequently for plan completion
            const checkInterval = setInterval(() => {
                const planResults = document.querySelector('.plan-results, [style*="Training Plan"], [style*="Generated Plan"], h2, h3');
                if (planResults && (planResults.textContent.includes('Plan') || planResults.textContent.includes('Week'))) {
                    submitBtn.innerHTML = '✅ Plan Generated Successfully';
                    submitBtn.classList.add('completed');
                    submitBtn.style.background = '#4CAF50';
                    clearInterval(checkInterval);
                }
            }, 2000);
            
            // Clear the interval after 30 seconds to prevent indefinite checking
            setTimeout(() => {
                clearInterval(checkInterval);
            }, 30000);
            
            // Failsafe: Re-enable after 60 seconds in case of errors
            setTimeout(() => {
                if (submitBtn.disabled) {
                    submitBtn.innerHTML = originalText;
                    submitBtn.disabled = false;
                    submitBtn.style.opacity = '1';
                    submitBtn.style.cursor = 'pointer';
                    submitBtn.style.background = '';
                }
            }, 60000);
        });
        
        // Reset submission state if user navigates back
        window.addEventListener('pageshow', function(event) {
            if (event.persisted) {
                const generateBtn = document.getElementById('generate-btn');
                if (generateBtn && generateBtn.disabled) {
                    generateBtn.disabled = false;
                    generateBtn.innerHTML = 'Generate My V<span class="vita-person">🧍‍♂️</span>TA Plan';
                    generateBtn.style.opacity = '1';
                    generateBtn.style.cursor = 'pointer';
                    generateBtn.classList.remove('completed');
                }
            }
        });
        
        // Add event listeners for premade plans
        document.addEventListener('DOMContentLoaded', function() {
            const runPlan = document.getElementById('run_plan');
            const unifiedPlanType = document.getElementById('unified_plan_type');
            
            if (runPlan) {
                runPlan.addEventListener('change', handleRunPlanChange);
            }
            
            if (unifiedPlanType) {
                unifiedPlanType.addEventListener('change', handleUnifiedPlanTypeChange);
            }
            
            // Initialize vita toggle visual states
            initializeVitaToggles();
        });
    </script>
</body>
</html>
"""

@app.route('/')
def root():
    """Redirect root to mobile interface."""
    return redirect(url_for('mobile_route'))

@app.route('/mobile', methods=['GET', 'POST'])
def mobile_route():
    """Enhanced mobile interface with centralized validation AND all oct3 functionality."""
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    if request.method == 'GET':
        today_hours, tomorrow_hours = get_current_and_future_hours()
        return render_template_string(
            MODERN_MOBILE_TEMPLATE, 
            today_hours=today_hours, 
            tomorrow_hours=tomorrow_hours,
            error=None  # No error on initial load
        )
    
    # POST request handling
    form_data = dict(request.form)
    
    # Helper function to safely extract form values
    def safe_get_form_value(data, key, default=''):
        value = data.get(key, default)
        if isinstance(value, list):
            return value[0] if value else default
        return value if value else default
    
    # Handle unified plan type conversion
    unified_plan_type = safe_get_form_value(form_data, 'unified_plan_type', '')
    if unified_plan_type:
        if unified_plan_type.endswith('_daily'):
            form_data['plan_type'] = 'individual' if 'individual' in unified_plan_type else 'group'
        elif unified_plan_type.endswith('_fitness'):
            form_data['fitness_goals'] = unified_plan_type.replace('_fitness', '')
        elif unified_plan_type.startswith(('hm_', 'm_')):
            form_data['athletic_goal'] = unified_plan_type
        
        logger.info(f"Converted unified_plan_type '{unified_plan_type}'")
    
    # Enhanced logging for debugging (from oct3)
    session_id = safe_get_form_value(form_data, 'session_id', '')
    phone_number = safe_get_form_value(form_data, 'phone_number', '')
    user_email = safe_get_form_value(form_data, 'new_user_email', '')
    confirm_plan = safe_get_form_value(form_data, 'confirm_plan', '')
    
    logger.info(f"Mobile UI: Session ID = '{session_id}'")
    logger.critical(f"🔥 MOBILE UI DEBUG: phone={phone_number}, email={user_email}, confirm={confirm_plan}")
    
    # Extract key form fields
    user_type = safe_get_form_value(form_data, 'user_type', '')
    action = safe_get_form_value(form_data, 'action', '')
    regenerate_plan = safe_get_form_value(form_data, 'regenerate_plan', '')
    
    logger.info(f"POST received: user_type={user_type}, action={action}, regenerate={regenerate_plan}")
    
    # Handle regenerate - redirect to clean form (from oct3)
    if action == 'regenerate_plan' or regenerate_plan == 'true':
        logger.info("Regenerate requested - redirecting to clean form")
        if session_id:
            try:
                cleanup_expired_sessions()
                logger.info(f"Clearing session: {session_id}")
            except Exception as e:
                logger.warning(f"Session clear error: {e}")
        
        return redirect(url_for('mobile_route'))
    
    # =============================================================================
    # CENTRALIZED VALIDATION - Phase 1 Integration
    # =============================================================================
    
    # Only validate for new users attempting to generate plans
    if user_type == 'new' and action == 'get_forecast':
        logger.info("Performing centralized validation for new user")
        
        # Use centralized validator (Phase 1)
        is_valid, error_message = form_validator.validate_and_format_errors(
            form_data, 
            user_type
        )
        
        if not is_valid:
            logger.warning(f"Validation failed: {error_message}")
            
            # Return to form with error message
            today_hours, tomorrow_hours = get_current_and_future_hours()
            return render_template_string(
                MODERN_MOBILE_TEMPLATE,
                today_hours=today_hours,
                tomorrow_hours=tomorrow_hours,
                error=error_message  # Pass error to template
            )
        
        logger.info("Validation passed - proceeding with plan generation")
    
    # If we reach here, validation passed or user is existing user
    # Continue with normal workflow
    
    try:
        # Call the multi-agent workflow
        result = run_agent_workflow(form_data)
        
        # Check if result indicates LLM failure
        final_html = result.get('final_html', '')
        
        # Detect LLM validation failure in the response
        if any(phrase in final_html for phrase in [
            'Unable to Generate Training Plan',
            'LLM failed',
            'validation failed',
            'Plan generation failed'
        ]):
            # Add retry button to error response
            retry_button = """
            <div style='margin: 30px auto; text-align: center; max-width: 400px;'>
                <form method='GET' action='/mobile'>
                    <button type='submit' style='
                        width: 100%;
                        padding: 20px;
                        background: linear-gradient(135deg, #667eea, #764ba2);
                        color: white;
                        border: none;
                        border-radius: 16px;
                        font-size: 18px;
                        font-weight: 700;
                        cursor: pointer;
                        box-shadow: 0 8px 20px rgba(102, 126, 234, 0.3);
                        transition: all 0.3s ease;
                    ' onmouseover='this.style.transform="translateY(-2px)"' 
                       onmouseout='this.style.transform="translateY(0)"'>
                        🔄 Try Generating Plan Again
                    </button>
                </form>
                <p style='margin-top: 15px; color: #666; font-size: 14px; line-height: 1.5;'>
                    Click above to return to the form.<br>
                    Your information will be cleared for a fresh start.
                </p>
            </div>
            """
            
            # Insert before closing body tag
            if '</body>' in final_html:
                final_html = final_html.replace('</body>', retry_button + '</body>')
            else:
                final_html += retry_button
            
            return final_html
        
        # Normal successful response
        if result.get('is_mobile'):
            if result.get('session_id'):
                logger.info(f"Session ID preserved: {result['session_id']}")
            return result['final_html']
        else:
            today_hours, tomorrow_hours = get_current_and_future_hours()
            return render_template_string(
                MODERN_MOBILE_TEMPLATE,
                today_hours=today_hours,
                tomorrow_hours=tomorrow_hours,
                error="Something went wrong. Please try again."
            )
    
    except Exception as e:
        logger.error(f"Error in mobile route: {e}", exc_info=True)
        
        # Check if this is an LLM-related error
        error_str = str(e)
        is_llm_error = any(phrase in error_str.lower() for phrase in [
            'llm',
            'validation failed',
            'generation failed',
            'invalid plan',
            'empty response'
        ])
        
        if is_llm_error:
            # Show user-friendly LLM error with retry button
            error_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Plan Generation Failed</title>
            </head>
            <body style='margin: 0; padding: 20px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh;'>
                <div style='max-width: 600px; margin: 40px auto; background: white; border-radius: 20px; padding: 40px; box-shadow: 0 10px 40px rgba(0,0,0,0.2);'>
                    <div style='text-align: center; margin-bottom: 30px;'>
                        <div style='font-size: 64px; margin-bottom: 20px;'>⚠️</div>
                        <h1 style='color: #ee5a6f; margin: 0 0 10px 0; font-size: 28px;'>Plan Generation Failed</h1>
                        <p style='color: #666; font-size: 16px; line-height: 1.6;'>
                            The AI was unable to generate a complete, validated training plan.
                        </p>
                    </div>
                    
                    <div style='background: #f8f9fa; padding: 20px; border-radius: 12px; margin-bottom: 30px; border-left: 4px solid #ff9800;'>
                        <h3 style='margin: 0 0 10px 0; color: #333; font-size: 16px;'>What Happened:</h3>
                        <p style='margin: 0; color: #666; font-size: 14px; line-height: 1.5;'>
                            The AI system did not provide a complete plan that meets our safety validation standards. 
                            We never show incomplete or unvalidated plans.
                        </p>
                    </div>
                    
                    <div style='background: #e3f2fd; padding: 20px; border-radius: 12px; margin-bottom: 30px; border-left: 4px solid #2196F3;'>
                        <h3 style='margin: 0 0 10px 0; color: #333; font-size: 16px;'>Technical Details:</h3>
                        <p style='margin: 0; color: #555; font-size: 13px; font-family: monospace; word-break: break-word;'>
                            {error_str[:300]}
                        </p>
                    </div>
                    
                    <div style='background: #fff3e0; padding: 20px; border-radius: 12px; margin-bottom: 30px;'>
                        <h3 style='margin: 0 0 15px 0; color: #333; font-size: 16px;'>What You Can Do:</h3>
                        <ul style='margin: 0; padding-left: 20px; color: #666; font-size: 14px; line-height: 1.8;'>
                            <li><strong>Try again</strong> - Click the button below to regenerate</li>
                            <li><strong>Check inputs</strong> - Ensure all form fields are filled correctly</li>
                            <li><strong>Contact support</strong> - If issue persists after 2-3 attempts</li>
                        </ul>
                    </div>
                    
                    <form method='GET' action='/mobile'>
                        <button type='submit' style='
                            width: 100%;
                            padding: 20px;
                            background: linear-gradient(135deg, #667eea, #764ba2);
                            color: white;
                            border: none;
                            border-radius: 16px;
                            font-size: 18px;
                            font-weight: 700;
                            cursor: pointer;
                            box-shadow: 0 8px 20px rgba(102, 126, 234, 0.3);
                            transition: all 0.3s ease;
                        ' onmouseover='this.style.transform="translateY(-2px)"; this.style.boxShadow="0 12px 30px rgba(102, 126, 234, 0.4)"' 
                           onmouseout='this.style.transform="translateY(0)"; this.style.boxShadow="0 8px 20px rgba(102, 126, 234, 0.3)"'>
                            🔄 Try Again - Return to Form
                        </button>
                    </form>
                    
                    <p style='text-align: center; margin-top: 20px; color: #999; font-size: 13px;'>
                        Your information will be cleared for a fresh start
                    </p>
                </div>
            </body>
            </html>
            """
            return error_html
        
        # Generic non-LLM error
        today_hours, tomorrow_hours = get_current_and_future_hours()
        return render_template_string(
            MODERN_MOBILE_TEMPLATE,
            today_hours=today_hours,
            tomorrow_hours=tomorrow_hours,
            error=f"An error occurred: {str(e)}"
        )


@app.route('/stats')
def stats_route():
    """Simple stats endpoint for monitoring."""
    try:
        stats = get_session_statistics()
        return jsonify(stats)
    except Exception as e:
        logging.error(f"Error getting stats: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    # Start the session cleanup scheduler in a separate thread
    cleanup_thread = threading.Thread(target=run_scheduler, daemon=True)
    cleanup_thread.start()
    
    logging.info("🚀 Starting VitaApp Modern Mobile UI on port 5008")
    logging.info("📱 Access the app at: http://localhost:5008/mobile")
    
    app.run(host='0.0.0.0', port=5008, debug=True)