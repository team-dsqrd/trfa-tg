// Telegram Web App Payment System
class PaymentManager {
    constructor() {
        this.tg = window.Telegram.WebApp;
        this.stripe = null;
        this.selectedPlan = null;
        this.pricing = null;
        this.platform = this.detectPlatform();

        // Initialize Telegram Web App
        this.tg.ready();
        this.tg.expand();

        // Set theme
        this.applyTelegramTheme();

        // Initialize payment systems
        this.init();
    }

    detectPlatform() {
        const userAgent = navigator.userAgent.toLowerCase();
        const isIOS = /iphone|ipad|ipod/.test(userAgent);
        const isAndroid = /android/.test(userAgent);
        const isMobile = isIOS || isAndroid;

        return {
            isIOS,
            isAndroid,
            isMobile,
            isDesktop: !isMobile,
            supportsApplePay: isIOS && window.ApplePaySession,
            supportsGooglePay: isAndroid && window.google?.payments?.api
        };
    }

    applyTelegramTheme() {
        if (this.tg.themeParams) {
            const root = document.documentElement;
            Object.entries(this.tg.themeParams).forEach(([key, value]) => {
                root.style.setProperty(`--tg-theme-${key.replace(/_/g, '-')}`, value);
            });
        }
    }

    async init() {
        try {
            // Show loading
            this.showSection('loading');

            // Get user data and pricing
            await this.loadUserData();
            await this.loadPricing();

            // Initialize Stripe
            await this.initializeStripe();

            // Initialize native payment methods
            await this.initializeNativePayments();

            // Show payment options
            this.showSection('payment-options');

        } catch (error) {
            console.error('Initialization failed:', error);
            this.showError('Failed to load payment options. Please try again.');
        }
    }

    async loadUserData() {
        // Get user data from Telegram Web App
        this.userData = {
            telegramId: this.tg.initDataUnsafe?.user?.id,
            firstName: this.tg.initDataUnsafe?.user?.first_name,
            username: this.tg.initDataUnsafe?.user?.username,
            languageCode: this.tg.initDataUnsafe?.user?.language_code
        };

        console.log('User data loaded:', this.userData);
    }

    async loadPricing() {
        try {
            // Get geo-based pricing from backend
            const response = await fetch('/api/get-pricing', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Telegram-Init-Data': this.tg.initData
                },
                body: JSON.stringify({
                    telegramId: this.userData.telegramId,
                    languageCode: this.userData.languageCode
                })
            });

            if (!response.ok) {
                throw new Error('Failed to fetch pricing');
            }

            const pricingData = await response.json();

            this.pricing = {
                monthly: {
                    price: pricingData.monthly_price,
                    currency: pricingData.currency,
                    region: pricingData.region_name
                },
                single: {
                    price: pricingData.pay_per_use_price,
                    currency: pricingData.currency,
                    region: pricingData.region_name
                }
            };

            // Update UI with geo-based pricing
            document.getElementById('monthly-price').textContent = this.pricing.monthly.price;
            document.getElementById('single-price').textContent = this.pricing.single.price;

            // Update region display if element exists
            const regionElement = document.getElementById('pricing-region');
            if (regionElement) {
                regionElement.textContent = this.pricing.monthly.region;
            }

        } catch (error) {
            console.error('Failed to load pricing:', error);
            // Fallback to default US pricing
            this.pricing = {
                monthly: { price: 10.00, currency: 'USD', region: 'Global' },
                single: { price: 1.00, currency: 'USD', region: 'Global' }
            };

            // Update UI with fallback pricing
            document.getElementById('monthly-price').textContent = this.pricing.monthly.price;
            document.getElementById('single-price').textContent = this.pricing.single.price;
        }
    }

    async initializeStripe() {
        try {
            // In production, get this from your backend
            const publishableKey = 'pk_test_...'; // Replace with actual key
            this.stripe = Stripe(publishableKey);

            // Create card element
            const elements = this.stripe.elements();
            this.cardElement = elements.create('card', {
                style: {
                    base: {
                        fontSize: '16px',
                        color: '#424770',
                        '::placeholder': {
                            color: '#aab7c4',
                        },
                    },
                },
            });

            this.cardElement.mount('#card-element');

            // Enable pay button when card is complete
            this.cardElement.on('change', (event) => {
                const payButton = document.getElementById('card-pay-button');
                payButton.disabled = !event.complete;
            });

        } catch (error) {
            console.error('Stripe initialization failed:', error);
        }
    }

    async initializeNativePayments() {
        // Initialize Apple Pay
        if (this.platform.supportsApplePay) {
            await this.initializeApplePay();
            document.getElementById('apple-pay-container').style.display = 'block';
        }

        // Initialize Google Pay
        if (this.platform.supportsGooglePay) {
            await this.initializeGooglePay();
            document.getElementById('google-pay-container').style.display = 'block';
        }

        // Always show card payment and Telegram Stars as fallbacks
        document.getElementById('card-payment').style.display = 'block';
        document.getElementById('telegram-stars').style.display = 'block';
    }

    async initializeApplePay() {
        try {
            const button = document.getElementById('apple-pay-button');
            button.addEventListener('click', () => this.processApplePay());
        } catch (error) {
            console.error('Apple Pay initialization failed:', error);
        }
    }

    async initializeGooglePay() {
        try {
            const paymentsClient = new google.payments.api.PaymentsClient({
                environment: 'TEST' // Change to 'PRODUCTION' for live
            });

            const button = paymentsClient.createButton({
                onClick: () => this.processGooglePay()
            });

            document.getElementById('google-pay-button').appendChild(button);
        } catch (error) {
            console.error('Google Pay initialization failed:', error);
        }
    }

    selectPlan(planType) {
        this.selectedPlan = planType;
        document.getElementById('payment-methods').style.display = 'block';

        // Scroll to payment methods
        document.getElementById('payment-methods').scrollIntoView({
            behavior: 'smooth'
        });
    }

    async processApplePay() {
        if (!this.selectedPlan) return;

        try {
            this.showSection('processing');

            const paymentRequest = {
                countryCode: 'US',
                currencyCode: this.pricing[this.selectedPlan].currency,
                supportedNetworks: ['visa', 'masterCard', 'amex'],
                merchantCapabilities: ['supports3DS'],
                total: {
                    label: 'TheRedFlagApp Premium',
                    amount: this.pricing[this.selectedPlan].price.toString()
                }
            };

            const session = new ApplePaySession(3, paymentRequest);

            session.onvalidatemerchant = async (event) => {
                // Validate merchant with your backend
                const merchantSession = await this.validateApplePayMerchant(event.validationURL);
                session.completeMerchantValidation(merchantSession);
            };

            session.onpaymentauthorized = async (event) => {
                const result = await this.processPayment('apple_pay', {
                    payment: event.payment
                });

                if (result.success) {
                    session.completePayment(ApplePaySession.STATUS_SUCCESS);
                    this.showSuccess();
                } else {
                    session.completePayment(ApplePaySession.STATUS_FAILURE);
                    this.showError(result.error);
                }
            };

            session.begin();

        } catch (error) {
            console.error('Apple Pay failed:', error);
            this.showError('Apple Pay failed. Please try another payment method.');
        }
    }

    async processGooglePay() {
        if (!this.selectedPlan) return;

        try {
            this.showSection('processing');

            const paymentDataRequest = {
                apiVersion: 2,
                apiVersionMinor: 0,
                allowedPaymentMethods: [{
                    type: 'CARD',
                    parameters: {
                        allowedAuthMethods: ['PAN_ONLY', 'CRYPTOGRAM_3DS'],
                        allowedCardNetworks: ['MASTERCARD', 'VISA']
                    },
                    tokenizationSpecification: {
                        type: 'PAYMENT_GATEWAY',
                        parameters: {
                            gateway: 'stripe',
                            stripeVersion: '2020-08-27',
                            stripePublishableKey: 'pk_test_...' // Your Stripe key
                        }
                    }
                }],
                merchantInfo: {
                    merchantId: 'your-merchant-id',
                    merchantName: 'TheRedFlagApp'
                },
                transactionInfo: {
                    totalPriceStatus: 'FINAL',
                    totalPrice: this.pricing[this.selectedPlan].price.toString(),
                    currencyCode: this.pricing[this.selectedPlan].currency
                }
            };

            const paymentsClient = new google.payments.api.PaymentsClient({
                environment: 'TEST'
            });

            const paymentData = await paymentsClient.loadPaymentData(paymentDataRequest);

            const result = await this.processPayment('google_pay', {
                paymentData: paymentData
            });

            if (result.success) {
                this.showSuccess();
            } else {
                this.showError(result.error);
            }

        } catch (error) {
            console.error('Google Pay failed:', error);
            this.showError('Google Pay failed. Please try another payment method.');
        }
    }

    async processCardPayment() {
        if (!this.selectedPlan || !this.cardElement) return;

        try {
            this.showSection('processing');

            const { error, paymentMethod } = await this.stripe.createPaymentMethod({
                type: 'card',
                card: this.cardElement,
                billing_details: {
                    name: this.userData.firstName,
                },
            });

            if (error) {
                throw new Error(error.message);
            }

            const result = await this.processPayment('card', {
                paymentMethodId: paymentMethod.id
            });

            if (result.success) {
                this.showSuccess();
            } else {
                this.showError(result.error);
            }

        } catch (error) {
            console.error('Card payment failed:', error);
            this.showError(error.message || 'Card payment failed. Please try again.');
        }
    }

    async processPayment(paymentMethod, paymentData) {
        try {
            // Call your backend API to process the payment
            const response = await fetch('/api/process-payment', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    telegramId: this.userData.telegramId,
                    planType: this.selectedPlan,
                    paymentMethod: paymentMethod,
                    paymentData: paymentData,
                    pricing: this.pricing[this.selectedPlan]
                })
            });

            const result = await response.json();
            return result;

        } catch (error) {
            console.error('Payment processing failed:', error);
            return { success: false, error: 'Payment processing failed' };
        }
    }

    async payWithTelegramStars() {
        if (!this.selectedPlan) return;

        try {
            // Use Telegram's native payment system
            const invoice = {
                title: this.selectedPlan === 'monthly' ? 'Monthly Premium' : 'Single Analysis',
                description: 'TheRedFlagApp Premium Features',
                payload: `${this.selectedPlan}_${this.userData.telegramId}`,
                currency: 'XTR', // Telegram Stars
                prices: [{
                    label: this.selectedPlan === 'monthly' ? 'Monthly Subscription' : 'Single Analysis',
                    amount: Math.round(this.pricing[this.selectedPlan].price * 100) // Convert to Telegram Stars
                }]
            };

            // Send invoice data back to bot
            this.tg.sendData(JSON.stringify({
                action: 'telegram_payment',
                invoice: invoice
            }));

        } catch (error) {
            console.error('Telegram Stars payment failed:', error);
            this.showError('Telegram payment failed. Please try again.');
        }
    }

    showSection(sectionId) {
        const sections = ['loading', 'payment-options', 'processing', 'success', 'error'];
        sections.forEach(id => {
            document.getElementById(id).style.display = id === sectionId ? 'block' : 'none';
        });
    }

    showSuccess() {
        this.showSection('success');

        // Send success data to bot
        this.tg.sendData(JSON.stringify({
            action: 'payment_success',
            planType: this.selectedPlan
        }));
    }

    showError(message) {
        this.showSection('error');
        document.getElementById('error-message').textContent = message;
    }

    retryPayment() {
        this.showSection('payment-options');
    }

    closeMiniApp() {
        this.tg.close();
    }

    async validateApplePayMerchant(validationURL) {
        // This should call your backend to validate with Apple
        const response = await fetch('/api/apple-pay/validate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ validationURL })
        });
        return await response.json();
    }
}

// Global functions for button clicks
function selectPlan(planType) {
    window.paymentManager.selectPlan(planType);
}

function payWithTelegramStars() {
    window.paymentManager.payWithTelegramStars();
}

function retryPayment() {
    window.paymentManager.retryPayment();
}

function closeMiniApp() {
    window.paymentManager.closeMiniApp();
}

// Add event listeners
document.addEventListener('DOMContentLoaded', () => {
    // Initialize payment manager
    window.paymentManager = new PaymentManager();

    // Add card payment button listener
    document.getElementById('card-pay-button').addEventListener('click', () => {
        window.paymentManager.processCardPayment();
    });
});

// Handle Telegram Web App events
window.addEventListener('load', () => {
    // Handle back button
    Telegram.WebApp.onEvent('backButtonClicked', () => {
        // Navigate back or close
        Telegram.WebApp.close();
    });

    // Handle main button
    Telegram.WebApp.onEvent('mainButtonClicked', () => {
        // Handle main button actions if needed
    });
});