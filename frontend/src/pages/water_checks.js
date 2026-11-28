        import {workspace} from '../workspace.js';
        import {el} from '../dom.js';

        const page = {
  "title": "水表与实际捕集桶",
  "module": "桶样与捕集读数",
  "caption": "桶样与捕集读数",
  "detail": "登记水表、集液桶双读数和浊度。历史受控桶样仅用于拟合背景。",
  "path": "/water_checks",
  "columns": [
    {
      "name": "code",
      "label": "编号"
    },
    {
      "name": "bay",
      "label": "工位"
    },
    {
      "name": "expected_l",
      "label": "水表出水 L"
    },
    {
      "name": "actual_l",
      "label": "桶中回收 L"
    },
    {
      "name": "cloud_ntu",
      "label": "浊度 NTU"
    },
    {
      "name": "baseline",
      "label": "已签基线"
    }
  ],
  "layout": "stack",
  "view": "table",
  "actions": [
    {
      "name": "weigh_bucket",
      "label": "登记洗车桶样",
      "path": "/water_checks/weigh-bucket",
      "fields": [
        {
          "name": "code",
          "label": "桶样号",
          "kind": "text",
          "initial": "WC-X"
        },
        {
          "name": "bay",
          "label": "工位号",
          "kind": "text",
          "initial": "BAY-P"
        },
        {
          "name": "expected_l",
          "label": "水表出水 L",
          "kind": "float",
          "initial": 46
        },
        {
          "name": "actual_l",
          "label": "回收 L",
          "kind": "float",
          "initial": 14
        },
        {
          "name": "cloud_ntu",
          "label": "浊度 NTU",
          "kind": "float",
          "initial": 28
        }
      ],
      "help": "使用当次水表数字和桶中实读。",
      "roles": [
        "operator",
        "reviewer"
      ],
      "success": "已写入"
    }
  ]
};

        export const {title} = page;
        export const key = "water_checks";
        export async function render(root, role) {
          await workspace(root, role, page);

        }
