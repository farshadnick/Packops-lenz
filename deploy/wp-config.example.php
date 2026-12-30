<?php
// Add these constants before "That's all, stop editing!" in actual wp-config.php.
// This is an example, not a complete wp-config file.
define('PACKTERM_CALLBACK_URL', 'https://learn.packops.ir/auth/callback');
define('PACKTERM_BRIDGE_KEY', 'REPLACE_WITH_EXACT_SAME_64_HEX_KEY_AS_SERVICE');
define('PACKTERM_ENTITLEMENT_MODE', 'woocommerce');
define('PACKTERM_RESOURCE_ID', 9309);
// Only enable after validating existing site policy for paid processing orders.
define('PACKTERM_ALLOW_PAID_PROCESSING', false);
