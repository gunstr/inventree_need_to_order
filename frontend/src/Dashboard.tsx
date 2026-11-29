// Import for type checking and utilities
import {
  checkPluginVersion,
  getDetailUrl,
  type InvenTreePluginContext,
  ModelType,
  StylishText
} from '@inventreedb/ui';
import {
  Alert,
  Badge,
  Button,
  Group,
  Loader,
  Modal,
  NumberFormatter,
  Paper,
  SimpleGrid,
  Stack,
  Table,
  Text,
  UnstyledButton
} from '@mantine/core';
import { IconAlertCircle, IconPackage } from '@tabler/icons-react';
import { useCallback, useEffect, useRef, useState } from 'react';

// Interface for a part that needs to be ordered
interface PartToOrder {
  part_id: number;
  part_name: string;
  part_description: string;
  part_image_url: string;
  required: number;
  allocated: number;
  in_stock: number;
  available: number;
  deficit: number;
  on_order: number;
  in_build: number;
  need_to_order: number;
}

// Interface for the API response
interface NeedToOrderResponse {
  parts: PartToOrder[];
  total_count: number;
  total_deficit: number;
  total_on_order: number;
  total_in_build: number;
  total_need_to_order: number;
}

/**
 * Dashboard widget component
 */
function NeedToOrderDashboardItem({
  context
}: {
  context: InvenTreePluginContext;
}) {
  const [modalOpened, setModalOpened] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<NeedToOrderResponse | null>(null);
  const activeRequest = useRef<AbortController | null>(null);

  const pluginName: string = 'Need To Order';

  const fetchData = useCallback(async () => {
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;
    setLoading(true);
    setError(null);

    try {
      const response = await context.api.get<NeedToOrderResponse>(
        '/plugin/need-to-order/api/need-to-order/',
        { signal: controller.signal }
      );

      if (
        !response.data ||
        !Array.isArray(response.data.parts) ||
        !Number.isInteger(response.data.total_count) ||
        response.data.total_count !== response.data.parts.length
      ) {
        throw new Error('Unexpected response from the need to order API');
      }

      if (!controller.signal.aborted) {
        setData(response.data);
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        const errorMessage =
          err instanceof Error ? err.message : 'Unknown error occurred';
        setError(errorMessage);
        console.error('Error fetching need to order data:', err);
      }
    } finally {
      if (activeRequest.current === controller) {
        activeRequest.current = null;
        setLoading(false);
      }
    }
  }, [context.api]);

  useEffect(() => {
    const refreshWhenVisible = () => {
      if (document.visibilityState === 'visible') {
        void fetchData();
      }
    };

    refreshWhenVisible();
    document.addEventListener('visibilitychange', refreshWhenVisible);
    const interval = window.setInterval(refreshWhenVisible, 10 * 60 * 1000);

    return () => {
      document.removeEventListener('visibilitychange', refreshWhenVisible);
      window.clearInterval(interval);
      activeRequest.current?.abort();
      activeRequest.current = null;
    };
  }, [fetchData]);

  /**
   * Render the modal with the parts table
   */
  const renderModal = () => {
    if (loading || error || !data) {
      return (
        <Modal
          opened={modalOpened}
          onClose={() => setModalOpened(false)}
          title={pluginName}
        >
          {error ? (
            <Alert
              icon={<IconAlertCircle size={16} />}
              color='red'
              title='Error'
            >
              {error}
              <Button variant='subtle' onClick={() => void fetchData()}>
                Retry
              </Button>
            </Alert>
          ) : (
            <Loader size='sm' aria-label='Loading need to order data' />
          )}
        </Modal>
      );
    }

    if (data.total_count === 0) {
      return (
        <Modal
          opened={modalOpened}
          onClose={() => setModalOpened(false)}
          title={pluginName}
          size='lg'
        >
          <Stack gap='md'>
            <Alert
              icon={<IconAlertCircle size={16} />}
              title='No parts to order'
            >
              All build and sales order requirements are covered by allocated
              stock, available stock, purchase orders, or active builds.
            </Alert>
          </Stack>
        </Modal>
      );
    }

    return (
      <Modal
        opened={modalOpened}
        onClose={() => setModalOpened(false)}
        title={pluginName}
        styles={{ content: { flex: '0 1 auto', width: 'max-content' } }}
      >
        <Stack gap='md'>
          {/* Summary section */}
          <Paper withBorder p='md' radius='md'>
            <SimpleGrid cols={{ base: 1, sm: 2, md: 5 }} spacing='sm'>
              <div>
                <Text size='sm' color='dimmed'>
                  Parts to Order
                </Text>
                <NumberFormatter value={data.total_count} thousandSeparator />
              </div>
              <div>
                <Text size='sm' color='dimmed'>
                  Total Deficit
                </Text>
                <NumberFormatter value={data.total_deficit} thousandSeparator />
              </div>
              <div>
                <Text size='sm' color='dimmed'>
                  Total On Order
                </Text>
                <NumberFormatter
                  value={data.total_on_order}
                  thousandSeparator
                />
              </div>
              <div>
                <Text size='sm' color='dimmed'>
                  Total In Build
                </Text>
                <NumberFormatter
                  value={data.total_in_build}
                  thousandSeparator
                />
              </div>
              <div>
                <Text size='sm' color='dimmed'>
                  Total Need To Order
                </Text>
                <NumberFormatter
                  value={data.total_need_to_order}
                  thousandSeparator
                />
              </div>
            </SimpleGrid>
          </Paper>

          {/* Parts table */}
          <div style={{ maxHeight: '60vh', overflow: 'auto' }}>
            <Table striped highlightOnHover stickyHeader>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Part Name</Table.Th>
                  <Table.Th align='right'>Required</Table.Th>
                  <Table.Th align='right'>Allocated</Table.Th>
                  <Table.Th align='right'>In Stock</Table.Th>
                  <Table.Th align='right'>Available</Table.Th>
                  <Table.Th align='right'>Deficit</Table.Th>
                  <Table.Th align='right'>On Order</Table.Th>
                  <Table.Th align='right'>In Build</Table.Th>
                  <Table.Th align='right'>Need To Order</Table.Th>
                  <Table.Th align='center'>Action</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {data.parts.map((part) => (
                  <Table.Tr key={part.part_id}>
                    <Table.Td>
                      <Stack gap={0}>
                        <Text fw={500}>{part.part_name}</Text>
                        {part.part_description && (
                          <Text size='sm' color='dimmed'>
                            {part.part_description}
                          </Text>
                        )}
                      </Stack>
                    </Table.Td>
                    <Table.Td align='right'>
                      <NumberFormatter
                        value={part.required}
                        thousandSeparator
                      />
                    </Table.Td>
                    <Table.Td align='right'>
                      <NumberFormatter
                        value={part.allocated}
                        thousandSeparator
                      />
                    </Table.Td>
                    <Table.Td align='right'>
                      <NumberFormatter
                        value={part.in_stock}
                        thousandSeparator
                      />
                    </Table.Td>
                    <Table.Td align='right'>
                      <NumberFormatter
                        value={part.available}
                        thousandSeparator
                      />
                    </Table.Td>
                    <Table.Td align='right'>
                      <NumberFormatter value={part.deficit} thousandSeparator />
                    </Table.Td>
                    <Table.Td align='right'>
                      <NumberFormatter
                        value={part.on_order}
                        thousandSeparator
                      />
                    </Table.Td>
                    <Table.Td align='right'>
                      <NumberFormatter
                        value={part.in_build}
                        thousandSeparator
                      />
                    </Table.Td>
                    <Table.Td align='right'>
                      <Badge color='red' variant='light'>
                        <NumberFormatter
                          value={part.need_to_order}
                          thousandSeparator
                        />
                      </Badge>
                    </Table.Td>
                    <Table.Td align='center'>
                      <Button
                        component='a'
                        href={`${getDetailUrl(ModelType.part, part.part_id, true)}details`}
                        size='sm'
                        variant='light'
                      >
                        View
                      </Button>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </div>
        </Stack>
      </Modal>
    );
  };

  return (
    <>
      <UnstyledButton
        aria-label='Show parts that need to be ordered'
        onClick={() => {
          setModalOpened(true);
          void fetchData();
        }}
        style={{ width: '100%', color: 'var(--mantine-primary-color-filled)' }}
      >
        <Group gap='xs' wrap='nowrap' justify='space-between' align='center'>
          <Group gap='xs' wrap='nowrap'>
            <IconPackage size={20} />
            <StylishText size='md'>{pluginName}</StylishText>
          </Group>
          {loading ? (
            <Loader size='sm' aria-label='Loading need to order data' />
          ) : error ? (
            <IconAlertCircle
              color='var(--mantine-color-red-filled)'
              aria-label='Calculation failed'
            />
          ) : (
            <Text
              size='20px'
              aria-label={`${data?.total_count ?? 0} parts to order`}
            >
              <NumberFormatter
                value={data?.total_count ?? 0}
                thousandSeparator
              />
            </Text>
          )}
        </Group>
      </UnstyledButton>
      {renderModal()}
    </>
  );
}

/**
 * This is the function which is called by InvenTree to render the actual dashboard
 * component
 */
export function RenderNeedToOrderDashboardItem(
  context: InvenTreePluginContext
) {
  checkPluginVersion(context);
  return <NeedToOrderDashboardItem context={context} />;
}
