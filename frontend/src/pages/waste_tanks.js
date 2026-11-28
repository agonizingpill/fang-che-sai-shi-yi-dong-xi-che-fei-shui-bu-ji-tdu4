        import {request} from '../api.js';
        import {actionForm} from '../controls.js';
        import {el} from '../dom.js';
        import {dataView, status, titleBlock} from '../widgets.js';

        const page = {
  "title": "共享废水箱预留与称重",
  "module": "共享废水箱容量调度",
  "caption": "共享废水箱工作台",
  "detail": "几处洗车工位共用一只废水箱。接单时按同工位已签桶样拟合的回收量 95% 预测上界预留箱容；估不出来或余量不足即暂缓。称重后用实收替掉预留，开洗与称重断线重试均不重复扣减。",
  "tankColumns": [
    {"name": "code", "label": "废水箱"},
    {"name": "capacity_l", "label": "总容量 L"},
    {"name": "used_closed_l", "label": "已结算实收 L"},
    {"name": "reserved_open_l", "label": "未结预留 L"},
    {"name": "remaining_l", "label": "剩余箱容 L"}
  ],
  "openColumns": [
    {"name": "code", "label": "预留单号"},
    {"name": "tank", "label": "废水箱"},
    {"name": "bay", "label": "工位"},
    {"name": "planned_l", "label": "计划用水 L"},
    {"name": "reserved_l", "label": "预留 L"},
    {"name": "state", "label": "状态"}
  ],
  "actions": [
    {
      "name": "register_tank",
      "label": "登记共享废水箱",
      "path": "/waste_tanks/register",
      "fields": [
        {"name": "code", "label": "废水箱号", "kind": "text", "initial": "TANK-1"},
        {"name": "capacity_l", "label": "总容量 L", "kind": "float", "initial": 200}
      ],
      "help": "登记几处工位共用的废水箱与容量。",
      "roles": ["operator", "reviewer"],
      "success": "已登记"
    },
    {
      "name": "accept_order",
      "label": "接单并预留箱容",
      "path": "/tank_reservations/accept-order",
      "fields": [
        {"name": "code", "label": "预留单号", "kind": "text", "initial": "RSV-1"},
        {"name": "tank", "label": "废水箱号", "kind": "text", "initial": "TANK-1"},
        {"name": "bay", "label": "工位号", "kind": "text", "initial": "BAY-P"},
        {"name": "planned_l", "label": "计划用水 L", "kind": "float", "initial": 44}
      ],
      "help": "按同工位已签桶样拟合回收量 95% 上界预留；估不出或余量不足将暂缓。",
      "roles": ["operator", "reviewer"],
      "success": "已预留"
    },
    {
      "name": "start_wash",
      "label": "开洗（重试不重复扣减）",
      "path": "/tank_reservations/start-wash",
      "fields": [
        {"name": "code", "label": "预留单号", "kind": "text", "initial": "RSV-1"}
      ],
      "help": "把预留单推进到已开洗；断线重发幂等，不再次占用箱容。",
      "roles": ["operator", "reviewer"],
      "success": "已开洗"
    },
    {
      "name": "weigh_reservation",
      "label": "称重并按实收结算",
      "path": "/tank_reservations/weigh",
      "fields": [
        {"name": "code", "label": "预留单号", "kind": "text", "initial": "RSV-1"},
        {"name": "actual_l", "label": "实收回收 L", "kind": "float", "initial": 40}
      ],
      "help": "用实收替掉预留；超出预留也照实入账，重发同值幂等。",
      "roles": ["operator", "reviewer"],
      "success": "已称重"
    }
  ]
};

        export const {title} = page;
        export const key = "waste_tanks";
        export async function render(root, role) {
          const tankPanel = el('section', {class:'ledger', 'aria-label':'剩余箱容'});
          const openPanel = el('section', {class:'ledger', 'aria-label':'未结预留'});
          const refresh = async () => {
            try {
              const [tanks, opens] = await Promise.all([
                request('/waste_tanks'), request('/tank_reservations/open')]);
              tankPanel.replaceChildren(el('h2',{},'剩余箱容'),
                dataView(tanks, page.tankColumns, 'table'));
              openPanel.replaceChildren(el('h2',{},'未结预留'),
                dataView(opens, page.openColumns, 'table'));
            } catch (error) {
              tankPanel.replaceChildren(status(error.message, 'error'));
            }
          };
          const actions = page.actions.filter(x => x.roles.includes(role));
          root.replaceChildren(titleBlock(page.module, page.title, page.detail),
            el('div', {class:'work stack'},
              el('div', {class:'records'}, tankPanel, openPanel),
              actions.length ? el('section', {class:'actions'},
                actions.map(x => actionForm(x, refresh))) : null));
          await refresh();
        }
