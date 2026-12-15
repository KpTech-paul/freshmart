let cart = [];
const money = n => new Intl.NumberFormat('en-RW').format(n) + ' RWF';
document.querySelectorAll('.tabs button').forEach(btn => btn.addEventListener('click', () => {
  document.querySelectorAll('.tabs button').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.panel').forEach(p=>p.classList.add('hidden'));
  document.getElementById(btn.dataset.tab).classList.remove('hidden');
  if(btn.dataset.tab==='inventory') loadInventory();
  if(btn.dataset.tab==='reports') loadReport();
}));
async function api(path, options={}) {
  const response = await fetch('/api'+path, {headers:{'Content-Type':'application/json'},...options});
  const data = await response.json();
  if(!response.ok) throw new Error(data.detail || 'Request failed');
  return data;
}
async function loadProducts(){
  try{
    const q=document.getElementById('search').value;
    const products=await api('/products'+(q?'?q='+encodeURIComponent(q):''));
    document.getElementById('products').innerHTML=products.map(p=>`<div class="product" onclick="addToCart(${p.id},'${p.name.replace(/'/g,"\\'")}',${p.price},${p.stock})"><strong>${p.name}</strong><small>${p.sku} · Stock ${p.stock}</small><b>${money(p.price)}</b></div>`).join('') || '<p class="muted">No products found.</p>';
  }catch(e){document.getElementById('products').textContent=e.message}
}
function addToCart(id,name,price,stock){
  if(stock<1){alert('Out of stock');return}
  const item=cart.find(x=>x.id===id);
  if(item){if(item.qty>=stock){alert('Not enough stock');return}item.qty++}
  else cart.push({id,name,price,qty:1});
  renderCart();
}
function renderCart(){
  const el=document.getElementById('cart');
  if(!cart.length){el.textContent='Select a product to begin.';return}
  el.innerHTML=cart.map(x=>`<div class="cart-row"><span>${x.name} × ${x.qty}</span><b>${money(x.price*x.qty)}</b></div>`).join('')+`<div class="cart-row"><strong>Total</strong><strong>${money(cart.reduce((s,x)=>s+x.price*x.qty,0))}</strong></div>`;
}
async function checkout(){
  const msg=document.getElementById('checkoutMsg');
  if(!cart.length){msg.textContent='Add a product first.';return}
  try{
    for(const item of cart){
      await api('/sales',{method:'POST',body:JSON.stringify({product_id:item.id,quantity:item.qty,customer_phone:document.getElementById('phone').value||null})});
    }
    cart=[];renderCart();msg.textContent='Sale completed successfully.';loadProducts();
  }catch(e){msg.textContent=e.message}
}
async function loadInventory(){
  const rows=await api('/inventory');
  document.getElementById('inventoryTable').innerHTML='<table><thead><tr><th>SKU</th><th>Product</th><th>Branch</th><th>Stock</th></tr></thead><tbody>'+rows.map(x=>`<tr><td>${x.sku}</td><td>${x.name}</td><td>${x.branch_id}</td><td>${x.stock}</td></tr>`).join('')+'</tbody></table>';
}
async function loadReport(){
  const r=await api('/sales/daily');
  document.getElementById('salesCount').textContent=r.sales_count;
  document.getElementById('revenue').textContent=money(r.revenue_rwf);
}
async function placeOrder(){
  const msg=document.getElementById('orderMsg');
  try{
    const result=await api('/suppliers/orders',{method:'POST',body:JSON.stringify({supplier_name:document.getElementById('supplier').value,product_name:document.getElementById('orderProduct').value,quantity:Number(document.getElementById('orderQty').value)})});
    msg.textContent='Order #'+result.id+' created.';
  }catch(e){msg.textContent=e.message}
}
loadProducts();
