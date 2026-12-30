<?php
/**
 * Plugin Name: PackOps PackTerm Auth Bridge
 * Description: First-party, one-use authorization-code bridge for the private PackTerm 1 service.
 * Version: 1.0.0
 * Requires PHP: 7.4
 * Author: PackOps
 */
defined('ABSPATH') || exit;

function packterm_bridge_config() {
    $callback = defined('PACKTERM_CALLBACK_URL') ? PACKTERM_CALLBACK_URL : '';
    $key = defined('PACKTERM_BRIDGE_KEY') ? PACKTERM_BRIDGE_KEY : '';
    $mode = defined('PACKTERM_ENTITLEMENT_MODE') ? PACKTERM_ENTITLEMENT_MODE : 'woocommerce';
    $resource = defined('PACKTERM_RESOURCE_ID') ? PACKTERM_RESOURCE_ID : 0;
    $allow_processing = defined('PACKTERM_ALLOW_PAID_PROCESSING') && PACKTERM_ALLOW_PAID_PROCESSING === true;
    $url = is_string($callback) ? wp_parse_url($callback) : false;
    if (!$url || ($url['scheme'] ?? '') !== 'https' || empty($url['host']) ||
        !preg_match('/\A[a-zA-Z0-9.\-]+\z/', $url['host']) ||
        ($url['path'] ?? '') !== '/auth/callback' ||
        isset($url['user']) || isset($url['pass']) || isset($url['query']) || isset($url['fragment']) ||
        !is_string($key) || !preg_match('/\A[a-fA-F0-9]{64}\z/', $key) ||
        !in_array($mode, array('woocommerce', 'tutor'), true) || !is_int($resource) || $resource < 1) {
        return new WP_Error('packterm_config', 'PackTerm bridge is not configured.', array('status' => 503));
    }
    return compact('callback', 'key', 'mode', 'resource', 'allow_processing');
}
function packterm_bridge_table() {
    global $wpdb;
    return $wpdb->prefix . 'packterm_auth_codes';
}
function packterm_bridge_activate() {
    global $wpdb;
    $table = packterm_bridge_table();
    $charset = $wpdb->get_charset_collate();
    require_once ABSPATH . 'wp-admin/includes/upgrade.php';
    dbDelta("CREATE TABLE $table (
        code_hash char(64) NOT NULL,
        challenge char(43) NOT NULL,
        user_id bigint unsigned NOT NULL,
        mode varchar(16) NOT NULL,
        resource_id bigint unsigned NOT NULL,
        expires bigint unsigned NOT NULL,
        PRIMARY KEY  (code_hash),
        KEY expiry (expires)
    ) $charset;");
}
register_activation_hook(__FILE__, 'packterm_bridge_activate');
function packterm_bridge_random() {
    return rtrim(strtr(base64_encode(random_bytes(32)), '+/', '-_'), '=');
}
function packterm_bridge_valid_token($value) {
    return is_string($value) && preg_match('/\A[A-Za-z0-9_-]{43}\z/', $value) === 1;
}
function packterm_bridge_challenge($verifier) {
    return rtrim(strtr(base64_encode(hash('sha256', $verifier, true)), '+/', '-_'), '=');
}
/**
 * Return true only for the exact current user and configured product.
 * WooCommerce CRUD APIs support both classic and HPOS order storage.
 * Conservative policy: completed orders are approved (including historical/manual
 * zero-value orders), paid processing is optional, all orders with any refund
 * are rejected pending manual reconciliation. No customer email or role bypass.
 */
function packterm_bridge_woocommerce_access($uid, $product_id, $allow_processing) {
    if (!function_exists('wc_get_orders') || !function_exists('wc_get_product') ||
        !wc_get_product($product_id)) {
        return new WP_Error('packterm_woo_unavailable', 'Membership verification unavailable.', array('status'=>503));
    }
    $statuses = $allow_processing ? array('wc-completed','wc-processing') : array('wc-completed');
    // Bounded pagination. Fail closed if there are unexpectedly many orders; admin
    // can reconcile offline rather than risk a slow unbounded lookup.
    for ($page = 1; $page <= 10; $page++) {
        $result = wc_get_orders(array(
            'customer_id' => $uid, 'status' => $statuses, 'type' => 'shop_order',
            'limit' => 50, 'paged' => $page, 'paginate' => true,
            'orderby' => 'date', 'order' => 'DESC', 'return' => 'objects',
        ));
        if (!is_object($result) || !isset($result->orders, $result->max_num_pages) || !is_array($result->orders)) {
            return new WP_Error('packterm_woo_unavailable', 'Membership verification unavailable.', array('status'=>503));
        }
        foreach ($result->orders as $order) {
            if ((int)$order->get_customer_id() !== $uid) { continue; }
            $status = $order->get_status();
            if ($status !== 'completed' && !($allow_processing && $status === 'processing' &&
                $order->is_paid() && $order->get_date_paid())) { continue; }
            if ((float)$order->get_total_refunded() > 0) { continue; }
            foreach ($order->get_items('line_item') as $item_id => $item) {
                // In WooCommerce a variation line has product_id (parent) and variation_id.
                $matches = (int)$item->get_product_id() === $product_id ||
                           (int)$item->get_variation_id() === $product_id;
                if ($matches && (float)$item->get_quantity() > 0 &&
                    (float)$order->get_qty_refunded_for_item($item_id) == 0) {
                    return true;
                }
            }
        }
        if ($page >= (int)$result->max_num_pages) { return false; }
    }
    return new WP_Error('packterm_woo_limit', 'Membership verification unavailable.', array('status'=>503));
}
/**
 * Optional TutorLMS mode. Exact course ID (not Woo product ID). Both current
 * EnrollmentModel::is_enrolled and older tutor_utils()->is_enrolled supported.
 * Reconfirm the completed record directly to avoid stale positive cache/filter.
 */
function packterm_bridge_tutor_access($uid, $course_id) {
    global $wpdb;
    if (!function_exists('tutor_utils') || get_post_type($course_id) !== 'courses') {
        return new WP_Error('packterm_tutor_unavailable', 'Membership verification unavailable.', array('status'=>503));
    }
    if (is_callable(array('Tutor\\Models\\EnrollmentModel','is_enrolled'))) {
        $enrollment = \Tutor\Models\EnrollmentModel::is_enrolled($course_id, $uid, true);
    } elseif (is_callable(array(tutor_utils(),'is_enrolled'))) {
        $enrollment = tutor_utils()->is_enrolled($course_id, $uid, true);
    } else {
        return new WP_Error('packterm_tutor_unavailable', 'Membership verification unavailable.', array('status'=>503));
    }
    if (!$enrollment || !is_object($enrollment) || empty($enrollment->ID)) { return false; }
    $confirmed = $wpdb->get_var($wpdb->prepare(
        "SELECT ID FROM {$wpdb->posts} WHERE ID=%d AND post_type='tutor_enrolled' AND post_status='completed' AND post_author=%d AND post_parent=%d",
        (int)$enrollment->ID, $uid, $course_id
    ));
    if ($wpdb->last_error) {
        return new WP_Error('packterm_tutor_unavailable', 'Membership verification unavailable.', array('status'=>503));
    }
    return (int)$confirmed === (int)$enrollment->ID;
}
function packterm_bridge_entitled($uid, $config) {
    if ($uid < 1 || !get_user_by('id', $uid)) { return false; }
    try {
        return $config['mode'] === 'woocommerce'
            ? packterm_bridge_woocommerce_access($uid, $config['resource'], $config['allow_processing'])
            : packterm_bridge_tutor_access($uid, $config['resource']);
    } catch (Throwable $e) {
        return new WP_Error('packterm_dependency', 'Membership verification unavailable.', array('status'=>503));
    }
}
function packterm_bridge_no_cache() {
    nocache_headers();
    header('Cache-Control: private, no-store, max-age=0');
    header('Referrer-Policy: no-referrer');
    header('X-Robots-Tag: noindex, nofollow');
}
function packterm_bridge_bounce($config, $params) {
    // Callback is a validated, fixed server configuration, never a request parameter.
    $allowed_host = wp_parse_url($config['callback'], PHP_URL_HOST);
    $allow = static function($hosts) use ($allowed_host) { $hosts[] = $allowed_host; return $hosts; };
    add_filter('allowed_redirect_hosts', $allow);
    packterm_bridge_no_cache();
    wp_safe_redirect(add_query_arg($params, $config['callback']), 303, 'PackTerm');
    exit;
}
function packterm_bridge_authorize() {
    packterm_bridge_no_cache();
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET' || !is_ssl()) {
        wp_die('HTTPS GET required.', 'PackTerm', array('response'=>403));
    }
    $config = packterm_bridge_config();
    if (is_wp_error($config)) { wp_die('PackTerm bridge is unavailable.', 'PackTerm', array('response'=>503)); }
    $state = isset($_GET['state']) && is_string($_GET['state']) ? wp_unslash($_GET['state']) : '';
    $challenge = isset($_GET['code_challenge']) && is_string($_GET['code_challenge']) ? wp_unslash($_GET['code_challenge']) : '';
    $method = isset($_GET['code_challenge_method']) && is_string($_GET['code_challenge_method']) ? wp_unslash($_GET['code_challenge_method']) : '';
    if (!packterm_bridge_valid_token($state) || !packterm_bridge_valid_token($challenge) || $method !== 'S256') {
        wp_die('Invalid login request.', 'PackTerm', array('response'=>400));
    }
    if (!is_user_logged_in()) {
        $back = add_query_arg(array('action'=>'packterm_authorize', 'state'=>$state,
             'code_challenge'=>$challenge, 'code_challenge_method'=>'S256'), admin_url('admin-post.php'));
        wp_safe_redirect(wp_login_url($back), 302, 'PackTerm');
        exit;
    }
    $uid = get_current_user_id();
    $eligible = packterm_bridge_entitled($uid, $config);
    if (is_wp_error($eligible)) { wp_die('Membership verification unavailable.', 'PackTerm', array('response'=>503)); }
    if ($eligible !== true) {
        packterm_bridge_bounce($config, array('state'=>$state, 'error'=>'access_denied'));
    }
    global $wpdb;
    $table = packterm_bridge_table();
    $now = time();
    if ($wpdb->query($wpdb->prepare("DELETE FROM $table WHERE expires<=%d", $now)) === false ||
        (int)$wpdb->get_var("SELECT COUNT(*) FROM $table") >= 5000) {
        wp_die('Try again later.', 'PackTerm', array('response'=>503));
    }
    $code = packterm_bridge_random();
    $inserted = $wpdb->insert($table, array(
        'code_hash'=>hash('sha256',$code), 'challenge'=>$challenge,
        'user_id'=>$uid, 'mode'=>$config['mode'], 'resource_id'=>$config['resource'], 'expires'=>$now+60,
    ), array('%s','%s','%d','%s','%d','%d'));
    if ($inserted !== 1) { wp_die('Could not authorize.', 'PackTerm', array('response'=>503)); }
    packterm_bridge_bounce($config, array('state'=>$state, 'code'=>$code));
}
add_action('admin_post_nopriv_packterm_authorize','packterm_bridge_authorize');
add_action('admin_post_packterm_authorize','packterm_bridge_authorize');

function packterm_bridge_permission(WP_REST_Request $request) {
    packterm_bridge_no_cache();
    if (!is_ssl()) { return new WP_Error('packterm_https', 'HTTPS required.', array('status'=>403)); }
    $config = packterm_bridge_config();
    if (is_wp_error($config)) { return $config; }
    $key = $request->get_header('x-packterm-bridge-key');
    if (!is_string($key) || !hash_equals($config['key'], $key)) {
        return new WP_Error('packterm_denied', 'Access denied.', array('status'=>403));
    }
    if (strlen($request->get_body()) > 4096) {
        return new WP_Error('packterm_size', 'Invalid body.', array('status'=>413));
    }
    return true;
}
function packterm_bridge_request_matches($data, $config) {
    return is_array($data) && isset($data['mode'], $data['resource_id']) &&
           $data['mode'] === $config['mode'] && is_int($data['resource_id']) &&
           $data['resource_id'] === $config['resource'];
}
function packterm_bridge_result($uid, $config) {
    $access = packterm_bridge_entitled($uid, $config);
    if (is_wp_error($access)) { return $access; }
    if ($access !== true) { return rest_ensure_response(array('eligible'=>false)); }
    return rest_ensure_response(array('eligible'=>true,'user_id'=>$uid,
        'mode'=>$config['mode'],'resource_id'=>$config['resource']));
}
function packterm_bridge_exchange(WP_REST_Request $request) {
    $config = packterm_bridge_config();
    if (is_wp_error($config)) { return $config; }
    $data = $request->get_json_params();
    if (!packterm_bridge_request_matches($data, $config) ||
        !packterm_bridge_valid_token($data['code'] ?? null) ||
        !packterm_bridge_valid_token($data['code_verifier'] ?? null)) {
        return new WP_Error('packterm_code','Invalid authorization request.',array('status'=>400));
    }
    global $wpdb;
    $table = packterm_bridge_table();
    $code_hash = hash('sha256', $data['code']);
    $now = time();
    $expected_challenge = packterm_bridge_challenge($data['code_verifier']);
    $row = $wpdb->get_row($wpdb->prepare("SELECT * FROM $table WHERE code_hash=%s AND expires>%d", $code_hash, $now));
    if ($wpdb->last_error) { return new WP_Error('packterm_db','Verification unavailable.',array('status'=>503)); }
    if (!$row || $row->mode !== $config['mode'] || (int)$row->resource_id !== $config['resource'] ||
        !hash_equals($row->challenge, $expected_challenge)) {
        return new WP_Error('packterm_code','Invalid or expired authorization code.',array('status'=>410));
    }
    // A code is consumed once even if two exchange requests arrive simultaneously.
    $deleted = $wpdb->query($wpdb->prepare(
        "DELETE FROM $table WHERE code_hash=%s AND challenge=%s AND expires>%d", $code_hash, $expected_challenge, $now));
    if ($deleted === false) { return new WP_Error('packterm_db','Verification unavailable.',array('status'=>503)); }
    if ($deleted !== 1) { return new WP_Error('packterm_code','Invalid or expired authorization code.',array('status'=>410)); }
    return packterm_bridge_result((int)$row->user_id, $config);
}
function packterm_bridge_entitlement(WP_REST_Request $request) {
    $config = packterm_bridge_config();
    if (is_wp_error($config)) { return $config; }
    $data = $request->get_json_params();
    if (!packterm_bridge_request_matches($data, $config) || !is_int($data['user_id'] ?? null) || $data['user_id'] < 1) {
        return new WP_Error('packterm_request','Invalid verification request.',array('status'=>400));
    }
    return packterm_bridge_result($data['user_id'], $config);
}
add_action('rest_api_init', static function() {
    foreach (array('exchange','entitlement') as $name) {
        register_rest_route('packterm-bridge/v1', '/' . $name, array(
            'methods'=>'POST', 'callback'=>'packterm_bridge_' . $name,
            'permission_callback'=>'packterm_bridge_permission',
        ));
    }
});

// Keep REST responses non-cacheable even after standard WP REST dispatch.
add_filter('rest_post_dispatch', static function($response, $server, $request) {
    if (strpos($request->get_route(), '/packterm-bridge/v1/') === 0) {
        $response->header('Cache-Control', 'private, no-store, max-age=0');
        $response->header('Pragma', 'no-cache');
        $response->header('Referrer-Policy', 'no-referrer');
    }
    return $response;
}, 10, 3);
