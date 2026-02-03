'use client';

import { useMemo, useState } from 'react';
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  flexRender,
  type SortingState,
  type ColumnDef,
} from '@tanstack/react-table';
import { ArrowUpDown, ArrowUp, ArrowDown } from 'lucide-react';
import type { ScoredLead } from '@/lib/types';

interface ResultsTableProps {
  data: ScoredLead[];
}

// Format date as M/D (e.g., "2/4")
function formatDateShort(dateValue: string | Date | null | undefined): string {
  if (!dateValue) return '';
  const date = typeof dateValue === 'string' ? new Date(dateValue) : dateValue;
  if (isNaN(date.getTime())) return '';
  return `${date.getMonth() + 1}/${date.getDate()}`;
}

// Get lead type letter (A = Auction, F = Foreclosure, O = Other)
function getLeadTypeLetter(leadType: string): string {
  if (leadType === 'AUCTION') return 'A';
  if (leadType === 'PREFORECLOSURE') return 'F';
  return 'O';
}

// Format Road Warrior preview name: "A91 Brandon 2/4"
function formatRoadWarriorName(row: ScoredLead): string {
  const typeLetter = getLeadTypeLetter(row.Lead_Type || 'OTHER');
  const score = row.Knock_Score || 0;
  const firstName = row.first_name
    ? String(row.first_name).trim().charAt(0).toUpperCase() + String(row.first_name).trim().slice(1).toLowerCase()
    : 'Unknown';

  let result = `${typeLetter}${score} ${firstName}`;

  // Add auction date for auctions
  if (row.Lead_Type === 'AUCTION' && row.auction_date) {
    const dateStr = formatDateShort(row.auction_date);
    if (dateStr) result += ` ${dateStr}`;
  }

  return result;
}

export default function ResultsTable({ data }: ResultsTableProps) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = useState('');

  const columns = useMemo<ColumnDef<ScoredLead>[]>(
    () => [
      {
        accessorKey: 'Knock_Score',
        header: 'Score',
        cell: (info) => (
          <span className="font-bold text-lg">
            {info.getValue() as number}
          </span>
        ),
        size: 70,
      },
      {
        id: 'preview',
        header: 'Preview',
        cell: (info) => {
          const row = info.row.original;
          const leadType = row.Lead_Type || 'OTHER';
          const bgColor = leadType === 'AUCTION'
            ? 'bg-red-100 text-red-800'
            : leadType === 'PREFORECLOSURE'
              ? 'bg-yellow-100 text-yellow-800'
              : 'bg-orange-100 text-orange-800';
          return (
            <span className={`px-2 py-1 rounded font-medium ${bgColor}`}>
              {formatRoadWarriorName(row)}
            </span>
          );
        },
        size: 160,
      },
      {
        accessorKey: 'address',
        header: 'Address',
        cell: (info) => info.getValue(),
        size: 200,
      },
      {
        accessorKey: 'city',
        header: 'City',
        size: 120,
      },
    ],
    []
  );

  const table = useReactTable({
    data,
    columns,
    state: {
      sorting,
      globalFilter,
    },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  return (
    <div>
      {/* Search */}
      <div className="mb-4">
        <input
          type="text"
          value={globalFilter}
          onChange={(e) => setGlobalFilter(e.target.value)}
          placeholder="Search leads..."
          className="input max-w-md"
        />
      </div>

      {/* Table */}
      <div className="overflow-auto max-h-[600px] border rounded-lg">
        <table className="results-table">
          <thead>
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <th
                    key={header.id}
                    onClick={header.column.getToggleSortingHandler()}
                    className="cursor-pointer select-none"
                    style={{ width: header.getSize() }}
                  >
                    <div className="flex items-center gap-1">
                      {flexRender(
                        header.column.columnDef.header,
                        header.getContext()
                      )}
                      {header.column.getIsSorted() === 'asc' ? (
                        <ArrowUp className="w-3 h-3" />
                      ) : header.column.getIsSorted() === 'desc' ? (
                        <ArrowDown className="w-3 h-3" />
                      ) : (
                        <ArrowUpDown className="w-3 h-3 text-gray-400" />
                      )}
                    </div>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Row count */}
      <div className="mt-2 text-sm text-gray-600">
        Showing {table.getFilteredRowModel().rows.length} of {data.length} leads
      </div>
    </div>
  );
}
