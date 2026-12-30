<?php
// Stubbed WordPress/WooCommerce API calls; executes the actual plugin code.
// Does not connect to WordPress, production, or any database.
namespace Tutor\Models {
    class EnrollmentModel {
        public static function is_enrolled($cid, $uid, $complete=true) {
            return $GLOBALS['tutor_record'];
        }
    }
}
namespace {
ob_start();
define('ABSPATH', __DIR__ . '/fake/');
define('PACKTERM_CALLBACK_URL','https://learn.example.test/auth/callback');
define('PACKTERM_BRIDGE_KEY',str_repeat('a',64));
define('PACKTERM_ENTITLEMENT_MODE','woocommerce');
define('PACKTERM_RESOURCE_ID',9309);
class WP_Error {
    public $code, $data;
    public function __construct($code,$message,$data=[]) {$this->code=$code;$this->data=$data;}
}
function is_wp_error($v){return $v instanceof WP_Error;}
function wp_parse_url($u,$component=-1){return parse_url($u,$component);}
function add_action(...$a){}
function add_filter(...$a){}
function register_activation_hook(...$a){}
function nocache_headers(){}
function is_ssl(){return $GLOBALS['ssl'];}
function get_user_by($field,$id){return $id === 7 || $id === 8 ? (object)['ID'=>$id] : false;}
function get_post_type($id){return $id === 555 ? 'courses':'product';}
function tutor_utils(){return new \stdClass();}
function rest_ensure_response($v){return $v;}
function wc_get_product($id){return $id === 9309 || $id === 9310 ? (object)['id'=>$id]:false;}
function wc_get_orders($args){
    $GLOBALS['last_query']=$args;
    $page=$args['paged'];
    return (object)['orders'=>$GLOBALS['orders'][$page]??[],'max_num_pages'=>count($GLOBALS['orders'])];
}
class WP_REST_Request {
    private $data,$key,$body;
    function __construct($data,$key=PACKTERM_BRIDGE_KEY,$body=null){$this->data=$data;$this->key=$key;$this->body=$body??json_encode($data);}
    function get_header($name){return $name==='x-packterm-bridge-key'?$this->key:'';}
    function get_body(){return $this->body;}
    function get_json_params(){return $this->data;}
}
class Item {
    function __construct(public $product=9309,public $variation=0,public $qty=1){}
    function get_product_id(){return $this->product;}
    function get_variation_id(){return $this->variation;}
    function get_quantity(){return $this->qty;}
}
class Order {
    function __construct(public $uid=7,public $status='completed',public $item=null,public $refund=0,public $qty_refund=0,public $paid=true,public $paid_date=true){$this->item??=new Item();}
    function get_customer_id(){return $this->uid;}
    function get_status(){return $this->status;}
    function get_total_refunded(){return $this->refund;}
    function get_items($type){return [10=>$this->item];}
    function get_qty_refunded_for_item($id){return $this->qty_refund;}
    function is_paid(){return $this->paid;}
    function get_date_paid(){return $this->paid_date;}
}
class DB {
    public $prefix='wp_', $posts='wp_posts', $last_error='', $codes=[];
    public function prepare($sql,...$args){return [$sql,$args];}
    public function get_var($p){
        if (is_array($p) && str_contains($p[0], 'tutor_enrolled')) {
            return $GLOBALS['tutor_db_confirm'] ? $p[1][0] : null;
        }
        return count($this->codes);
    }
    public function get_row($p){
        [$sql,$args]=$p;[$hash,$expires]=$args;
        $row=$this->codes[$hash]??null;
        return ($row && $row->expires>$expires)?$row:null;
    }
    public function query($p){
        [$sql,$args]=$p;[$hash,$ch,$expires]=$args;
        $row=$this->codes[$hash]??null;
        if ($row && $row->expires>$expires && $row->challenge===$ch) {
            unset($this->codes[$hash]);return 1;
        }
        return 0;
    }
}
$wpdb=new DB();$ssl=true;$orders=[];$tutor_record=false;$tutor_db_confirm=false;
require __DIR__.'/../wordpress-plugin/packterm-auth-bridge/packterm-auth-bridge.php';
$passed=0;
function check($name,$actual,$expected){
    global $passed;
    if ($actual!==$expected) {fwrite(STDERR,"FAIL $name\n");exit(1);}
    $passed++;echo "PASS $name\n";
}
function ordercase($name,$items,$expected,$allow=false) {
    $GLOBALS['orders']=[1=>$items];
    check($name,packterm_bridge_woocommerce_access(7,9309,$allow),$expected);
}
$config=packterm_bridge_config();
check('configuration fixed callback', $config['callback'], PACKTERM_CALLBACK_URL);
check('configuration correct Woo product', $config['resource'],9309);
ordercase('approved completed', [new Order()],true);
ordercase('manual completed without paid timestamp',[new Order(paid:false,paid_date:false)],true);
ordercase('wrong user ID / guest cannot qualify',[new Order(uid:8),new Order(uid:0)],false);
ordercase('wrong product',[new Order(item:new Item(9308))],false);
ordercase('variation parent product matches',[new Order(item:new Item(9309,9999))],true);
ordercase('exact configured variation matches',[new Order(item:new Item(9310,9309))],true);
ordercase('pending payment denied',[new Order(status:'pending')],false);
ordercase('cancelled denied',[new Order(status:'cancelled')],false);
ordercase('refunded denied',[new Order(status:'refunded')],false);
ordercase('any financial refund conservative denial',[new Order(refund:100)],false);
ordercase('zero-value refunded quantity denied',[new Order(qty_refund:-1)],false);
ordercase('processing denied by default',[new Order(status:'processing')],false);
ordercase('explicit paid processing allowed',[new Order(status:'processing')],true,true);
ordercase('processing lacking paid date denied',[new Order(status:'processing',paid_date:false)],false,true);
ordercase('second valid order grants after cancelled order',[new Order(status:'cancelled'),new Order()],true);
$orders=[1=>[new Order(item:new Item(2))],2=>[new Order()]];
check('second page exact order lookup',packterm_bridge_woocommerce_access(7,9309,false),true);
check('query uses customer ID',$last_query['customer_id'],7);
check('missing product fails closed',is_wp_error(packterm_bridge_woocommerce_access(7,99999,false)),true);
check('nonexistent WP account denied',packterm_bridge_entitled(99,$config),false);
$tutor_record=(object)['ID'=>123];$tutor_db_confirm=true;
check('Tutor active enrollment verified',packterm_bridge_tutor_access(7,555),true);
$tutor_db_confirm=false;
check('Tutor stale positive record denied',packterm_bridge_tutor_access(7,555),false);
$tutor_record=false;
check('Tutor missing enrollment denied',packterm_bridge_tutor_access(7,555),false);
check('Tutor mode refuses Woo product ID',is_wp_error(packterm_bridge_tutor_access(7,9309)),true);
check('bridge bad key denied',is_wp_error(packterm_bridge_permission(new WP_REST_Request([],str_repeat('b',64)))),true);
$ssl=false;check('bridge HTTP denied',is_wp_error(packterm_bridge_permission(new WP_REST_Request([]))),true);$ssl=true;
check('bridge correct key accepted',packterm_bridge_permission(new WP_REST_Request([])),true);
check('large body rejected',is_wp_error(packterm_bridge_permission(new WP_REST_Request([],PACKTERM_BRIDGE_KEY,str_repeat('x',4097)))),true);
function issue($uid=7,$expiry=null){
    global $wpdb;
    $code=packterm_bridge_random();$verifier=packterm_bridge_random();
    $wpdb->codes[hash('sha256',$code)]=(object)['user_id'=>$uid,'challenge'=>packterm_bridge_challenge($verifier),
        'mode'=>'woocommerce','resource_id'=>9309,'expires'=>$expiry??time()+60];
    return ['code'=>$code,'code_verifier'=>$verifier,'mode'=>'woocommerce','resource_id'=>9309];
}
$orders=[1=>[new Order()]];
$payload=issue();
$wrong=$payload;$wrong['code_verifier']=packterm_bridge_random();
check('wrong verifier denied',is_wp_error(packterm_bridge_exchange(new WP_REST_Request($wrong))),true);
$wrong=$payload;$wrong['resource_id']=9308;
check('wrong resource ID denied',is_wp_error(packterm_bridge_exchange(new WP_REST_Request($wrong))),true);
$wrong=$payload;$wrong['mode']='tutor';
check('wrong mode denied',is_wp_error(packterm_bridge_exchange(new WP_REST_Request($wrong))),true);
check('eligible exchange returns exact identity and policy',packterm_bridge_exchange(new WP_REST_Request($payload)),['eligible'=>true,'user_id'=>7,'mode'=>'woocommerce','resource_id'=>9309]);
check('replayed code denied',is_wp_error(packterm_bridge_exchange(new WP_REST_Request($payload))),true);
check('expired code denied',is_wp_error(packterm_bridge_exchange(new WP_REST_Request(issue(7,time()-1)))),true);
$payload=issue();$orders=[1=>[new Order(status:'cancelled')]];
check('revoked before exchange denied',packterm_bridge_exchange(new WP_REST_Request($payload)),['eligible'=>false]);
check('replayed denied code cannot be retried',is_wp_error(packterm_bridge_exchange(new WP_REST_Request($payload))),true);
check('revoked membership recheck denied',packterm_bridge_entitlement(new WP_REST_Request(['mode'=>'woocommerce','resource_id'=>9309,'user_id'=>7])),['eligible'=>false]);
$orders=[1=>[new Order()]];
check('valid recheck',packterm_bridge_entitlement(new WP_REST_Request(['mode'=>'woocommerce','resource_id'=>9309,'user_id'=>7])),['eligible'=>true,'user_id'=>7,'mode'=>'woocommerce','resource_id'=>9309]);
check('identity field cannot be missing',is_wp_error(packterm_bridge_entitlement(new WP_REST_Request(['mode'=>'woocommerce','resource_id'=>9309]))),true);
echo "ALL $passed POLICY/BRIDGE CHECKS PASSED\n";
ob_end_flush();
}
