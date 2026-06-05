# app.py
import streamlit as st
import math

# ======================= 页面配置 =======================
st.set_page_config(page_title="转口贸易物流报价器", page_icon="📦", layout="centered")
st.title("📦 转口贸易物流自动报价器 (马来西亚换柜)")
st.markdown("根据货物参数，快速计算换柜、人工及产地证等费用。")

# ======================= 侧边栏：费用配置 =======================
with st.sidebar:
    st.header("⚙️ 费用参数配置")
    st.caption("在此调整您的实时报价费率")
    
    # 换柜基础操作费
    transfer_20gp = st.number_input("20GP 换柜基础操作费 (元)", value=1800, step=50)
    transfer_40gp = st.number_input("40GP / 40HQ 换柜基础操作费 (元)", value=2200, step=50)
    
    st.divider()
    # 纸箱人工费标准
    carton_handling_rate = st.number_input("人工标准 (每X箱需1人)", value=200, step=10)
    labor_cost_per_person = st.number_input("每个人工费用 (元)", value=300, step=10)
    
    st.divider()
    # 托盘附加费
    extra_fee_over_length = st.number_input("单托超长(>3米)附加费 (元/托)", value=300, step=50)
    extra_fee_over_weight = st.number_input("单托超重(>3吨)附加费 (元/托)", value=400, step=50)
    
    st.divider()
    # 产地证费用
    cert_fee = st.number_input("产地证费用 (元)", value=800, step=50)

# ======================= 核心计算函数 =======================
def calculate_quote(container_type, packing_type, config, 
                    carton_qty=None, 
                    pallet_qty=None, pallet_length_m=None, pallet_weight_kg=None):
    
    # 1. 获取换柜基础费
    transfer_fee = config["transfer_20gp"] if container_type == "20GP" else config["transfer_40gp"]
    extra_fee = 0
    detail = {}
    
    # 2. 根据包装类型计算费用
    if packing_type == "carton" and carton_qty:
        people_needed = math.ceil(carton_qty / config["carton_handling_rate"])
        labor_cost_total = people_needed * config["labor_cost_per_person"]
        extra_fee += labor_cost_total
        detail = {
            "type": "纸箱",
            "carton_qty": carton_qty,
            "people": people_needed,
            "labor_cost": labor_cost_total
        }
        
    elif packing_type == "pallet" and pallet_qty:
        over_length_fee = 0
        over_weight_fee = 0
        if pallet_length_m > 3.0:
            over_length_fee = pallet_qty * config["extra_fee_over_length"]
        if pallet_weight_kg > 3000:
            over_weight_fee = pallet_qty * config["extra_fee_over_weight"]
        extra_fee += over_length_fee + over_weight_fee
        detail = {
            "type": "托盘",
            "pallet_qty": pallet_qty,
            "over_length": pallet_length_m > 3.0,
            "over_weight": pallet_weight_kg > 3000,
            "over_length_fee": over_length_fee,
            "over_weight_fee": over_weight_fee,
        }
    
    # 3. 总费用
    total = transfer_fee + extra_fee + config["cert_fee"]
    return round(total, 2), detail

# ======================= 主交互界面 =======================
with st.form(key="quote_form"):
    col1, col2 = st.columns(2)
    with col1:
        goods_name = st.text_input("货物品名", placeholder="例如：电子产品")
        hs_code = st.text_input("海关编码 (HS Code)", placeholder="请输入6位以上的HS编码")
    with col2:
        container_type = st.selectbox("集装箱类型", ["20GP", "40GP / 40HQ"])
        packing_type = st.radio("包装方式", ["纸箱", "托盘"], horizontal=True)
    
    if packing_type == "纸箱":
        carton_qty = st.number_input("纸箱数量 (个)", min_value=1, step=10)
        carton_weight = st.number_input("单个纸箱重量 (公斤)", min_value=0.1, step=1.0, format="%.1f")
        pallet_qty = None
    else:
        pallet_qty = st.number_input("托盘数量 (托)", min_value=1, step=1)
        pallet_len = st.number_input("单托长度 (米)", min_value=0.1, step=0.1)
        pallet_weight = st.number_input("单托重量 (公斤)", min_value=1, step=100)
        carton_qty = None
    
    submitted = st.form_submit_button("🧮 计算总报价", use_container_width=True)

# ======================= 结果显示区 =======================
if submitted:
    # 获取侧边栏配置
    config = {
        "transfer_20gp": transfer_20gp,
        "transfer_40gp": transfer_40gp,
        "carton_handling_rate": carton_handling_rate,
        "labor_cost_per_person": labor_cost_per_person,
        "extra_fee_over_length": extra_fee_over_length,
        "extra_fee_over_weight": extra_fee_over_weight,
        "cert_fee": cert_fee,
    }
    
    if packing_type == "纸箱":
        total_price, detail = calculate_quote(
            container_type=container_type, packing_type="carton", config=config,
            carton_qty=carton_qty
        )
        with st.expander("📋 查看报价明细", expanded=True):
            st.markdown(f"- **纸箱数量：** {carton_qty} 个")
            st.markdown(f"- **总重量：** {carton_qty * carton_weight:.2f} 公斤")
            st.markdown(f"- **换柜人工：** {detail['people']} 人 (每{config['carton_handling_rate']}箱/人) × {config['labor_cost_per_person']}元 = {detail['labor_cost']} 元")
    
    else: # 托盘
        total_price, detail = calculate_quote(
            container_type=container_type, packing_type="pallet", config=config,
            pallet_qty=pallet_qty, pallet_length_m=pallet_len, pallet_weight_kg=pallet_weight
        )
        with st.expander("📋 查看报价明细", expanded=True):
            st.markdown(f"- **托盘数量：** {pallet_qty} 个")
            st.markdown(f"- **总重量：** {pallet_qty * pallet_weight:.2f} 公斤")
            if detail['over_length']:
                st.markdown(f"- ⚠️ **超长附加费：** 单托长度 {pallet_len}米 > 3米，加收 {detail['over_length_fee']} 元")
            if detail['over_weight']:
                st.markdown(f"- ⚠️ **超重附加费：** 单托重量 {pallet_weight}公斤 > 3000公斤，加收 {detail['over_weight_fee']} 元")
    
    # 显示最终报价
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("换柜基础费", f"{config['transfer_20gp' if container_type == '20GP' else 'transfer_40gp']} 元")
    col2.metric("包装/人工/附加费", f"{detail.get('labor_cost', 0) + detail.get('over_length_fee', 0) + detail.get('over_weight_fee', 0)} 元")
    col3.metric("产地证费用", f"{config['cert_fee']} 元")
    col4.metric("**总报价**", f"**{total_price} 元**")